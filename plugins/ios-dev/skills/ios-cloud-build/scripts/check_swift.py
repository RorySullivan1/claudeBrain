#!/usr/bin/env python3
"""Catch simple Swift mistakes on Linux, before a Mac run.

Three checks, each covering less of the app than the one before:
  1. syntax, in every Swift file
  2. compiling the app's files that use nothing from Apple's own frameworks, such as SwiftUI
  3. running the unit tests that need only those files
It lists what it left to the Mac. A pass here never means that the app builds.

    python3 check_swift.py                # the app in this folder
    python3 check_swift.py path/to/app    # the folder that holds project.yml or the Xcode project
    python3 check_swift.py --install      # first download Swift if needed (1.1 GB, 1.7 GB on disk)

--install takes Swift from swift.org, in the version that matches the app's .xcode-version, checks
its signature and keeps it in ~/.cache/ios-dev. Needs Python 3.9+; --install also curl, gpg and tar.

Exit code: 0 nothing found, 1 something to fix, 2 it couldn't check, for example with no Swift.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
import platform
import re
import shutil
import subprocess
import sys
import tempfile
from collections import Counter
from pathlib import Path

CACHE = Path(os.environ.get("XDG_CACHE_HOME") or Path.home() / ".cache") / "ios-dev"
RELEASES = "https://www.swift.org/api/v1/install/releases.json"
KEY_URL = "https://www.swift.org/keys/release-key-swift-6.x.asc"
KEY = "52BB7E3DE28A71BE22EC05FFEF80A866B47A981F"  # "Swift 6.x Release Signing Key"
UNUSED = ("*/sourcekit-lsp", "*/clangd", "*/docc", "*lldb*", "*sourcekitd*", "*/swift_static",
          "*/lib/swift/embedded")
STEP_SECONDS = 300
ANSI = re.compile(r"\x1b\[[0-9;]*m")

TEST_MODULES = {"Testing", "XCTest"}
PORTABLE = TEST_MODULES | {"Swift", "Foundation", "FoundationEssentials", "FoundationNetworking", "Dispatch",
                           "Observation", "Synchronization", "RegexBuilder"}
SKIPPED_FOLDERS = {".build", "build", "Pods", "Carthage", "DerivedData", "node_modules"}
IMPORT = re.compile(r"^[ \t]*(?:@\w+(?:\([^)]*\))?[ \t]+)*(?:(?:public|package|internal|fileprivate|private)[ \t]+)?"
                    r"import[ \t]+(?:(?:struct|class|enum|protocol|func|var|let|typealias)[ \t]+)?(\w+)", re.M)
# Used without an import of their own, and missing from Swift on Linux.
APPLE_ONLY = re.compile(r"\b(?:XCUI\w+|XCTAttachment|String\(localized|LocalizedStringResource|NSUbiquitousKeyValueStore"
                        r"|autoreleasepool)\b|(?:@objc|#selector)\b")
DECLARED = re.compile(r"\b(?:struct|class|enum|actor|protocol|typealias|func|var|let|case|macro)\s+`?(\w+)")
EXTENDED = re.compile(r"\bextension\s+(?:\w+\.)*(\w+)")
DIAGNOSTIC = re.compile(r"^(?P<file>/.+?\.swift):(?P<line>\d+):(?P<column>\d+): (?:fatal )?error: (?P<message>.+)$", re.M)
MISSING = re.compile(r"cannot find (?:\w+ )?'(\w+)|has no member '(\w+)")
UNCONFORMING = re.compile(r"type '(\w+)' does not conform|requires that '(\w+)' conform")
CLASHING = re.compile(r"invalid redeclaration of '(\w+)|'(\w+)' is ambiguous")
ISSUE = re.compile(r"^✘ Test (?P<test>.+?) recorded an issue.*? at (?P<spot>\S+\.swift:\d+(?::\d+)?): (?P<message>.+)$", re.M)
XC_FAILURE = re.compile(r"^(?P<spot>\S+?:\d+): error: (?P<test>\S+) : (?P<message>.+)$", re.M)
PASSED = re.compile(r"^✔ Test (?!run with )(.+?) (?:with .+ )?passed after|^Test Case '(.+?)' passed", re.M)
APPROACHABLE = ("DisableOutwardActorInference", "GlobalActorIsolatedTypesUsability", "InferIsolatedConformances",
                "InferSendableFromCaptures", "NonisolatedNonsendingByDefault")


class CannotCheck(Exception):
    pass


def run(*args: object, seconds: int | None = STEP_SECONDS) -> tuple[int, str]:
    command = [str(a) for a in args]
    try:
        done = subprocess.run(command, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, timeout=seconds)
    except FileNotFoundError:
        raise CannotCheck(f"{command[0]} is not installed") from None
    except subprocess.TimeoutExpired:
        raise CannotCheck(f"`{' '.join(command[:2])}` was still going after {seconds} seconds") from None
    # Since 6.4, `swift build` colours its errors even when nobody is at the terminal.
    return done.returncode, ANSI.sub("", done.stdout.decode("utf-8", "replace"))


# --- Swift itself -----------------------------------------------------------------------------

def pinned_xcode(app: Path) -> str:
    file = app / ".xcode-version"
    return file.read_text(encoding="utf-8").strip() if file.is_file() else ""


def numbers(version: str) -> tuple[int, ...]:
    found = [int(n) for n in re.findall(r"\d+", version)]
    while found and found[-1] == 0:  # 26.0 and 26 are the same Xcode
        found.pop()
    return tuple(found)


def matching_release(releases: list[dict], xcode: str) -> dict:
    """The newest Swift 6 release for this Xcode, or for the closest older one."""
    six = [r for r in releases if numbers(r["name"])[0] == 6]
    older = [r for r in six if numbers(r["xcode"]) <= numbers(xcode)] if xcode else six
    if not older:
        raise CannotCheck(f"no Swift 6 release goes with Xcode {xcode}")
    return max(older, key=lambda r: numbers(r["name"]))


def system() -> str:
    """This machine in swift.org's file names, such as ubuntu24.04 or debian12-aarch64."""
    try:
        text = Path("/etc/os-release").read_text(encoding="utf-8")
    except OSError:
        raise CannotCheck("--install works only on Linux; install Swift from https://www.swift.org/install") from None
    release = dict(re.findall(r'^(\w+)="?(.*?)"?$', text, re.M))
    if release.get("ID") not in ("ubuntu", "debian"):
        raise CannotCheck("--install knows only Ubuntu and Debian; install Swift from https://www.swift.org/install")
    return f"{release['ID']}{release.get('VERSION_ID', '')}" + (
        "-aarch64" if platform.machine() in ("aarch64", "arm64") else "")


def download(url: str, to: Path) -> None:
    code, out = run("curl", "-fsSL", "--compressed", "--retry", "3", "-o", to, url, seconds=None)
    if code:
        raise CannotCheck(f"couldn't download {url}: {out.strip()}. This session's network may block "
                          "www.swift.org or download.swift.org")


def check_signature(archive: Path, signature: Path, key: Path, home: Path) -> None:
    home.mkdir(mode=0o700)
    gpg = ("gpg", "--homedir", home, "--batch")
    run(*gpg, "--import", key)
    _, status = run(*gpg, "--status-fd", "1", "--verify", signature, archive)
    # GOODSIG is missing when the key has expired or been revoked.
    if "[GNUPG:] GOODSIG " not in status or f"[GNUPG:] VALIDSIG {KEY} " not in status:
        raise CannotCheck(f"{archive.name} is not signed by Swift's release key, so it was not installed")


def install(xcode: str) -> None:
    CACHE.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=CACHE) as folder:
        tmp = Path(folder)
        download(RELEASES, tmp / "releases.json")
        release = matching_release(json.loads((tmp / "releases.json").read_text(encoding="utf-8")), xcode)
        target = CACHE / f"swift-{release['name']}"
        if not target.exists():
            name, tag = system(), release["tag"]
            url = f"https://download.swift.org/{tag.lower()}/{name.replace('.', '')}/{tag}/{tag}-{name}.tar.gz"
            print(f"Downloading Swift {release['name']}, which goes with {release['xcode']}", flush=True)
            archive, signature = tmp / "swift.tar.gz", tmp / "swift.sig"
            download(KEY_URL, tmp / "key.asc")
            download(url + ".sig", signature)
            download(url, archive)
            check_signature(archive, signature, tmp / "key.asc", tmp / "gpg")
            unpacked = tmp / "swift"
            unpacked.mkdir()
            code, out = run("tar", "-xzf", archive, "-C", unpacked, "--strip-components=1",
                            *(f"--exclude={pattern}" for pattern in UNUSED), seconds=None)
            if code:
                raise CannotCheck(f"couldn't unpack Swift: {out.strip()[-300:]}")
            code, out = run(unpacked / "usr/bin/swift", "--version")
            if code:
                raise CannotCheck(f"Swift doesn't start on this machine: {out.strip()[-300:]}")
            unpacked.rename(target)
        (target / f"xcode-{xcode or 'any'}").touch()


def find_swift(xcode: str) -> tuple[Path, str]:
    """The folder that holds `swift`, and a note when it may not match the app's Xcode."""
    cached = sorted((p for p in CACHE.glob("swift-*") if (p / "usr/bin/swift").exists()),
                    key=lambda p: numbers(p.name))
    exact = [p for p in cached if (p / f"xcode-{xcode or 'any'}").exists()]
    if exact:
        return exact[-1] / "usr/bin", ""
    note = f"this Swift may not match Xcode {xcode}; --install gets the one that does" if xcode else ""
    if cached:
        return cached[-1] / "usr/bin", note
    if found := shutil.which("swift"):
        return Path(found).resolve().parent, note
    raise CannotCheck("Swift is not installed. Run this again with --install to download it, "
                      "or skip these checks and let the Mac run find the mistakes")


# --- The app's files --------------------------------------------------------------------------

def swift_files(app: Path) -> list[Path]:
    """Every Swift file git doesn't ignore, relative to the app's folder."""
    listed = subprocess.run(["git", "-C", str(app), "ls-files", "-coz", "--exclude-standard", "--", "*.swift"],
                            capture_output=True) if shutil.which("git") else None
    if listed and listed.returncode == 0:
        found = {Path(os.fsdecode(name)) for name in listed.stdout.split(b"\0") if name}
    else:
        found = {path.relative_to(app) for path in app.rglob("*.swift")}
    return sorted(p for p in found if (app / p).is_file() and not SKIPPED_FOLDERS & set(p.parts))


def setting(text: str, name: str) -> list[str]:
    """A build setting's values in project.yml or an Xcode project."""
    return re.findall(rf"\b{name}\b\"?\s*[:=]\s*\"?([\w.]+)", text)


def compiler_flags(app: Path) -> tuple[int, list[str]]:
    specs = [app / "project.yml", *app.glob("*.xcodeproj/project.pbxproj"), *app.rglob("*.xcconfig")]
    text = "\n".join(p.read_text(encoding="utf-8", errors="replace") for p in specs if p.is_file())
    # Xcode uses Swift 5 rules unless told otherwise. With several, the oldest gives no false errors.
    language = min((int(float(v)) for v in setting(text, "SWIFT_VERSION") if re.match(r"\d", v)), default=5)
    flags = []
    if "MainActor" in setting(text, "SWIFT_DEFAULT_ACTOR_ISOLATION"):
        flags += ["-default-isolation", "MainActor"]
    if {"YES", "true"} & set(setting(text, "SWIFT_APPROACHABLE_CONCURRENCY")):
        flags += [part for feature in APPROACHABLE for part in ("-enable-upcoming-feature", feature)]
    return language, flags


# --- The checks -------------------------------------------------------------------------------

class Report:
    def __init__(self, app: Path) -> None:
        self.app = app
        self.problems: dict[str, list[str]] = {}
        self.left: dict[Path, str] = {}
        self.compiled: list[Path] = []
        self.passed: list[str] = []
        self.notes: list[str] = []

    def problem(self, kind: str, text: str) -> None:
        lines = self.problems.setdefault(kind, [])
        if text not in lines:
            lines.append(text)


def diagnostics(output: str, root: Path) -> list[tuple[Path, str, str]]:
    """Each compiler error once, as (file relative to root, line:column, message)."""
    found = []
    for match in DIAGNOSTIC.finditer(output):
        path = Path(match["file"])
        if root in path.parents:
            error = (path.relative_to(root), f"{match['line']}:{match['column']}", match["message"])
            if error not in found:
                found.append(error)
    return found


def check_syntax(swift: Path, files: list[Path], report: Report) -> bool:
    code, out = run(swift / "swiftc", "-frontend", "-parse", "-diagnostic-style", "llvm",
                    *(report.app / f for f in files))
    errors = diagnostics(out, report.app)
    for file, spot, message in errors:
        report.problem("Syntax errors", f"{file}:{spot}: {message}")
    if code and not errors:
        raise CannotCheck(f"the Swift compiler failed: {out.strip()[-500:]}")
    return not errors


def read_tests(out: str, code: int, report: Report, where: dict[str, Path]) -> None:
    def place(spot: str) -> str:
        name, _, rest = Path(spot).name.partition(":")
        return f"{where.get(name, name)}:{rest}"

    failures = [*ISSUE.finditer(out), *XC_FAILURE.finditer(out)]
    for match in failures:
        spot = "" if match["spot"].startswith("<") else place(match["spot"]) + ": "
        report.problem("Failed tests", f"{match['test']}: {spot}{match['message']}")
    report.passed += [a or b for a, b in PASSED.findall(out)]
    if code and not failures:
        report.problem("Failed tests", "the tests stopped without a result:\n    "
                       + "\n    ".join(out.strip().splitlines()[-15:]))


def why_not_here(text: str, own: set[str]) -> str:
    """Why a file can't be compiled on Linux, or an empty string when it can."""
    if apple := sorted(set(IMPORT.findall(text)) - PORTABLE - own):
        return "uses " + ", ".join(apple)
    match = APPLE_ONLY.search(text)
    return f"uses {match[0]}{':)' if '(' in match[0] else ''}" if match else ""


def explain(error: tuple[Path, str, str], texts: dict[Path, str], left: dict[Path, str]) -> str:
    """Why an error may come from checking only part of the app, or an empty string when it is real."""
    _, _, message = error

    def name_in(pattern: re.Pattern) -> str:
        match = pattern.search(message)
        return next(filter(None, match.groups()), "") if match else ""

    for pattern, says in ((MISSING, DECLARED), (UNCONFORMING, EXTENDED)):
        if name := name_in(pattern):
            for path in left:
                if name in says.findall(texts[path]):
                    return f"needs {name} from {path}"
    if name := name_in(CLASHING):
        places = {path.parts[0] for path, text in texts.items() if name in DECLARED.findall(text)}
        if len(places) > 1:
            return f"{name} is declared in more than one folder, perhaps for separate targets"
    return ""


def manifest(module: str, language: int, flags: list[str], tests: bool) -> str:
    # On Linux, URLSession and its relatives live in a module of their own.
    settings = json.dumps([*flags, "-Xfrontend", "-import-module", "-Xfrontend", "FoundationNetworking"])
    test = f', .testTarget(name: "{module}LinuxTests", dependencies: ["{module}"], swiftSettings: s)' if tests else ""
    return f"""// swift-tools-version: 6.0
import PackageDescription
let s: [SwiftSetting] = [.unsafeFlags({settings})]
let package = Package(name: "Checks", targets: [.target(name: "{module}", swiftSettings: s){test}],
                      swiftLanguageModes: [.v{language}])
"""


def check_app(swift: Path, texts: dict[Path, str], report: Report, work: Path) -> None:
    """Compile and test the part of the app that needs no Apple framework, as a package of its own."""
    imports = {path: set(IMPORT.findall(text)) for path, text in texts.items()}
    tests = {path for path in texts if imports[path] & TEST_MODULES}
    tested = Counter(name for path in tests
                     for name in re.findall(r"@testable\s+import\s+(\w+)", texts[path]))
    module = tested.most_common(1)[0][0] if tested else "App"
    language, flags = compiler_flags(report.app)

    left = report.left
    repeated = Counter((path in tests, path.name) for path in texts)
    for path, text in texts.items():
        reason = why_not_here(text, {module} if path in tests else set())
        if not reason and repeated[path in tests, path.name] > 1:
            reason = "shares its file name with another file"
        if not reason and path in tests and "XCTest" in imports[path] and "-default-isolation" in flags:
            reason = "XCTest treats main-actor isolation differently on Linux"
        if reason:
            left[path] = reason

    package = work / "package"
    while True:
        chosen = [path for path in texts if path not in left]
        sources = [path for path in chosen if path not in tests]
        if not sources:
            left.update({path: "tests code that only the Mac can build" for path in chosen})
            return
        shutil.rmtree(package, ignore_errors=True)
        for path in chosen:
            to = package / ("Tests" if path in tests else "Sources") / (
                f"{module}LinuxTests" if path in tests else module) / path
            to.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(report.app / path, to)  # keeps the time, so an unchanged file isn't rebuilt
        has_tests = len(chosen) > len(sources)
        (package / "Package.swift").write_text(manifest(module, language, flags, has_tests), encoding="utf-8")
        where = ("--package-path", package, "--scratch-path", work / "build")
        code, out = run(swift / "swift", "build", *(["--build-tests"] if has_tests else []), *where,
                        "-Xswiftc", "-diagnostic-style=llvm")
        errors = [(Path(*file.parts[2:]), spot, message) for file, spot, message in diagnostics(out, package)
                  if len(file.parts) > 2]
        if code and not errors:
            raise CannotCheck(f"the build failed without naming a file: {out.strip()[-800:]}")
        partial = {error[0]: reason for error in errors if (reason := explain(error, texts, left))}
        if not partial:
            break
        left.update(partial)

    for file, spot, message in errors:
        report.problem("Compile errors", f"{file}:{spot}: {message}")
    if errors:
        return
    report.compiled += chosen
    if has_tests:
        code, out = run(swift / "swift", "test", "--skip-build", *where)
        read_tests(out, code, report, {path.name: path for path in chosen if path in tests})


def check_package(swift: Path, folder: Path, texts: dict[Path, str], report: Report, work: Path) -> None:
    """Build and test a Swift package inside the app, when nothing in it needs Apple's frameworks."""
    own = {path.relative_to(folder).parts[1] for path in texts if len(path.relative_to(folder).parts) > 2}
    reasons = {path: reason for path, text in texts.items()
               if path.name != "Package.swift" and (reason := why_not_here(text, own))}
    if reasons:
        first, reason = next(iter(reasons.items()))
        report.left.update({path: reasons.get(path, f"in the same package as {first}, which {reason}")
                            for path in texts})
        return
    has_tests = any(set(IMPORT.findall(text)) & TEST_MODULES for text in texts.values())
    where = ("--package-path", report.app / folder, "--scratch-path", work / "build",
             "--disable-automatic-resolution")
    code, out = run(swift / "swift", "build", *(["--build-tests"] if has_tests else []), *where,
                    "-Xswiftc", "-diagnostic-style=llvm")
    errors = diagnostics(out, report.app)
    for file, spot, message in errors:
        report.problem("Compile errors", f"{file}:{spot}: {message}")
    if code and not errors:
        report.left.update({path: "its package didn't build here" for path in texts})
        report.notes.append(f"{folder}: {out.strip()[-300:]}")
    if code:
        return
    report.compiled += texts
    if has_tests:
        code, out = run(swift / "swift", "test", "--skip-build", *where)
        read_tests(out, code, report, {path.name: path for path in texts})


def check(app: Path, swift: Path, note: str) -> Report:
    report = Report(app)
    if note:
        report.notes.append(note)
    files = swift_files(app)
    if not files:
        raise CannotCheck(f"no Swift files in {app}")
    if not check_syntax(swift, files, report):
        return report  # the later checks would only repeat these
    texts = {path: (app / path).read_text(encoding="utf-8", errors="replace") for path in files}
    work = CACHE / "work" / hashlib.sha256(str(app).encode()).hexdigest()[:16]
    packages: dict[Path, dict[Path, str]] = {}
    for path in files:
        if home := next((p for p in path.parents if p / "Package.swift" in files), None):
            packages.setdefault(home, {})[path] = texts.pop(path)
    for folder, contents in packages.items():
        check_package(swift, folder, contents, report, work / hashlib.sha256(str(folder).encode()).hexdigest()[:16])
    if texts:
        check_app(swift, texts, report, work / "app")
    return report


def render(report: Report, files_checked: str) -> str:
    out = [files_checked]
    for kind, lines in report.problems.items():
        out += [f"\n{kind} ({len(lines)})", *(f"  {line}" for line in lines)]
    if "Syntax errors" in report.problems:
        out.append("\nNothing was compiled or tested: fix the syntax first")
    else:
        out += [f"\nCompiled here ({len(report.compiled)})", *(f"  {p}" for p in report.compiled)]
        out += [f"\nTests passed here ({len(report.passed)})", *(f"  {name}" for name in report.passed)]
        out += [f"\nSyntax only, left to the Mac ({len(report.left)})",
                *(f"  {path}: {reason}" for path, reason in sorted(report.left.items()))]
    out += [f"\nNote: {note}" for note in report.notes]
    out.append("\nFix these before a Mac run" if report.problems
               else "\nNothing found. Only a Mac run shows that the app builds")
    return "\n".join(out)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("app", nargs="?", type=Path, default=Path("."), help="the app's folder; default: this one")
    parser.add_argument("--install", action="store_true", help="download the matching Swift first, if needed")
    args = parser.parse_args()
    app = args.app.resolve()
    if not app.is_dir():
        raise CannotCheck(f"{app} is not a folder")
    xcode = pinned_xcode(app)
    if args.install:
        install(xcode)
    swift, note = find_swift(xcode)
    report = check(app, swift, note)
    version = run(swift / "swift", "--version")[1]
    found = re.search(r"Swift version [\d.]+", version)
    print(render(report, f"{found[0] if found else 'Swift'} on {platform.system()}, checking {app}"))
    return 1 if report.problems else 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except CannotCheck as reason:
        print(f"not checked: {reason}", file=sys.stderr)
        sys.exit(2)
