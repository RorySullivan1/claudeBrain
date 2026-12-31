#!/usr/bin/env python3
"""Check check_swift.py: its choices offline, then planted mistakes in small apps with a real Swift.

The second part needs Swift, from `check_swift.py --install` or on PATH, and is skipped without it
unless --require-swift is given. It needs no network. The signature check needs gpg.

    python3 probe_check_swift.py [--require-swift]        # exit 0 = every case passed
"""
from __future__ import annotations

import os
import subprocess
import sys
import tempfile
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
SCRIPT = HERE.parent / "scripts" / "check_swift.py"
failures = 0

sys.path.insert(0, str(SCRIPT.parent))
import check_swift  # noqa: E402

PROJECT = 'settings:\n  base:\n    SWIFT_VERSION: "6.0"\n'
COUNTER = "struct Counter {\n    var value = 0\n    mutating func increment() { value += 1 }\n}\n"
COUNTER_TEST = ("import Testing\n@testable import Demo\n@Test func counts() {\n    var c = Counter()\n"
                "    c.increment()\n    #expect(c.value == 1)\n}\n")
VIEW = "import SwiftUI\nstruct CounterView: View {\n    var body: some View { Text(\"hi\") }\n}\n"
APP = {"project.yml": PROJECT, "App/Counter.swift": COUNTER, "App/CounterView.swift": VIEW,
       "UnitTests/CounterTests.swift": COUNTER_TEST}


def check(name: str, actual: object, expected: object) -> None:
    global failures
    ok = actual == expected
    failures += not ok
    print(f"{'ok  ' if ok else 'FAIL'} {name}" + ("" if ok else f"\n     expected {expected!r}\n     got      {actual!r}"))


def write(folder: Path, files: dict[str, str]) -> Path:
    for name, text in files.items():
        path = folder / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(text, encoding="utf-8")
    return folder


def refusal(call, *args: object) -> str:
    try:
        call(*args)
    except check_swift.CannotCheck as reason:
        return str(reason)
    return ""


# --- Offline ----------------------------------------------------------------------------------

RELEASES = [{"name": n, "xcode": x} for n, x in [
    ("5.10.1", "Xcode 15.4"), ("6.0", "Xcode 16"), ("6.2", "Xcode 26"), ("6.3.2", "Xcode 26.5"),
    ("6.3.3", "Xcode 26.6"), ("6.4.4", "Xcode 27.3")]]
for xcode, expected in {"26.6": "6.3.3", "26.0": "6.2", "26.5.1": "6.3.2", "": "6.4.4"}.items():
    check(f"Xcode {xcode or 'unpinned'} gets Swift {expected}",
          check_swift.matching_release(RELEASES, xcode)["name"], expected)
check("an Xcode older than Swift 6 is refused", refusal(check_swift.matching_release, RELEASES, "15.4"),
      "no Swift 6 release goes with Xcode 15.4")

with tempfile.TemporaryDirectory() as folder:
    tmp = Path(folder)
    write(tmp, {"swift.tar.gz": "not Swift"})
    home = tmp / "maker"
    home.mkdir(mode=0o700)
    gpg = ["gpg", "--homedir", str(home), "--batch", "--passphrase", ""]
    subprocess.run([*gpg, "--quick-gen-key", "Swift 6.x Release Signing Key", "ed25519", "sign"], check=True, capture_output=True)
    subprocess.run([*gpg, "--armor", "--output", str(tmp / "key.asc"), "--export"], check=True, capture_output=True)
    subprocess.run([*gpg, "--output", str(tmp / "swift.sig"), "--detach-sign", str(tmp / "swift.tar.gz")], check=True, capture_output=True)
    check("a download signed by another key is refused", refusal(
        check_swift.check_signature, tmp / "swift.tar.gz", tmp / "swift.sig", tmp / "key.asc", tmp / "gpg"),
        "swift.tar.gz is not signed by Swift's release key, so it was not installed")

    write(tmp / "app", APP)
    done = subprocess.run([sys.executable, SCRIPT, tmp / "app"], capture_output=True, text=True,
                          env={"PATH": str(tmp), "XDG_CACHE_HOME": str(tmp), "HOME": str(tmp)})
    check("with no Swift it checks nothing, and says so",
          (done.returncode, done.stdout, done.stderr.startswith("not checked: Swift is not installed")), (2, "", True))

for text, reason in {
    "import SwiftUI": "uses SwiftUI", "@preconcurrency import UIKit": "uses UIKit",
    "import struct Foundation.Date\nimport Observation": "", "// import SwiftUI": "",
    "import XCTest\nlet app = XCUIApplication()": "uses XCUIApplication",
    'let s = String(localized: "Hi")': "uses String(localized:)",
}.items():
    check(f"{text.splitlines()[-1]!r} is {'left to the Mac' if reason else 'compiled here'}",
          check_swift.why_not_here(text, set()), reason)

# --- With Swift -------------------------------------------------------------------------------

NET = """import Foundation
import Observation

struct Todo: Codable, Equatable { let id: Int; let title: String }

@Observable final class TodoStore {
    var todos: [Todo] = []
    func load(from url: URL, session: URLSession = .shared) async throws {
        let (data, _) = try await session.data(from: url)
        todos = try JSONDecoder().decode([Todo].self, from: data)
    }
}
"""
NET_TEST = """import Foundation
import Testing
@testable import Demo

@Test func loads() async throws {
    let file = FileManager.default.temporaryDirectory.appendingPathComponent(UUID().uuidString)
    try Data(#"[{"id": 1, "title": "Milk"}]"#.utf8).write(to: file)
    let todos = try JSONDecoder().decode([Todo].self, from: Data(contentsOf: file))
    #expect(todos == [Todo(id: 1, title: "Milk")])
    let store = TodoStore()
    #expect(store.todos.isEmpty)
}
"""
NEW_APP = ('settings:\n  base:\n    SWIFT_VERSION: "6.0"\n    SWIFT_DEFAULT_ACTOR_ISOLATION: MainActor\n'
           "    SWIFT_APPROACHABLE_CONCURRENCY: YES\n")
PACKAGE = ('// swift-tools-version: 6.0\nimport PackageDescription\nlet package = Package(name: "Logic", targets: ['
           '.target(name: "Logic"), .testTarget(name: "LogicTests", dependencies: ["Logic"])])\n')

# name: (files on top of APP, exit code, text the output must hold, text it must not hold)
CASES: dict[str, tuple[dict[str, str], int, list[str], list[str]]] = {
    "a sound app passes and its unit test runs": (
        {}, 0, ["Tests passed here (1)\n  counts()", "App/CounterView.swift: uses SwiftUI", "Only a Mac run"], []),
    "a syntax error in a SwiftUI file is found": (
        {"App/CounterView.swift": VIEW.replace("some View {", "some View {{")}, 1,
        ["Syntax errors", "App/CounterView.swift:"], ["Compiled here"]),
    "a type error in plain logic is found": (
        {"App/Counter.swift": COUNTER.replace("mutating ", "")}, 1,
        ["Compile errors (1)\n  App/Counter.swift:3:30: left side of mutating operator isn't mutable"], ["Tests passed here (1)"]),
    "a missing import is found": (
        {"App/Theme.swift": "let accent = Color.red\n"}, 1, ["cannot find 'Color' in scope"], []),
    "a wrong result fails its test": (
        {"App/Counter.swift": COUNTER.replace("+= 1", "+= 2")}, 1,
        ["Failed tests (1)\n  counts(): UnitTests/CounterTests.swift:6:"], []),
    "a failing XCTest is found": (
        {"UnitTests/OldTests.swift": "import XCTest\n@testable import Demo\nfinal class OldTests: XCTestCase {\n"
                                     "    func testStart() { XCTAssertEqual(Counter().value, 7) }\n}\n"}, 1,
        ["Failed tests (1)\n  OldTests.testStart: UnitTests/OldTests.swift:4:"], []),
    "a test that crashes is a failure": (
        {"App/Counter.swift": COUNTER.replace("value += 1", "fatalError()")}, 1, ["Failed tests (1)"], []),
    "a mistake in SwiftUI's own API is not found": (
        {"App/CounterView.swift": VIEW.replace('Text("hi")', 'Text("hi").fontt(.title)')}, 0,
        ["App/CounterView.swift: uses SwiftUI"], []),
    "logic that needs a type from a SwiftUI file is left to the Mac": (
        {"App/CounterView.swift": VIEW + "enum Theme { case dark }\n",
         "App/Settings.swift": "struct Settings { var theme = Theme.dark }\n"}, 0,
        ["App/Settings.swift: needs Theme from App/CounterView.swift", "Tests passed here (1)"], []),
    "networking and Xcode 26's main-actor default compile": (
        {"project.yml": NEW_APP, "App/TodoStore.swift": NET, "UnitTests/TodoTests.swift": NET_TEST}, 0,
        ["Tests passed here (2)"], []),
    "a type declared once per target isn't an error": (
        {"App/Shared.swift": "struct Entry {}\n", "Widget/Entry.swift": "struct Entry {}\n"}, 0,
        ["Entry is declared in more than one folder"], []),
    "a local package is tested on its own": (
        {"Logic/Package.swift": PACKAGE, "Logic/Sources/Logic/Add.swift": "func add(_ a: Int, _ b: Int) -> Int { a - b }\n",
         "Logic/Tests/LogicTests/AddTests.swift": "import Testing\n@testable import Logic\n@Test func adds() { #expect(add(1, 2) == 3) }\n"},
        1, ["Failed tests (1)\n  adds(): Logic/Tests/LogicTests/AddTests.swift:3:"], []),
}


def run_case(files: dict[str, str]) -> tuple[int, str]:
    with tempfile.TemporaryDirectory() as folder:
        # The work folder goes here too; the installed Swift stays where it is.
        done = subprocess.run([sys.executable, "-c", (
            "import sys; from pathlib import Path; sys.path.insert(0, sys.argv.pop(1)); import check_swift as c\n"
            "found = c.find_swift(''); c.find_swift = lambda xcode: (found[0], ''); c.CACHE = Path(sys.argv.pop(1))\n"
            "try: sys.exit(c.main())\n"
            "except c.CannotCheck as why: print('not checked:', why); sys.exit(2)"),
            str(SCRIPT.parent), str(Path(folder) / "cache"), str(write(Path(folder) / "app", APP | files))],
            stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
        return done.returncode, done.stdout


try:
    check_swift.find_swift("")
except check_swift.CannotCheck:
    print("skip the cases that need Swift: it is not installed")
    failures += "--require-swift" in sys.argv
else:
    with ThreadPoolExecutor(max_workers=os.cpu_count()) as pool:
        for (name, (_, code, wanted, unwanted)), (got, out) in zip(
                CASES.items(), pool.map(run_case, [case[0] for case in CASES.values()])):
            wrong = [f"missing {t!r}" for t in wanted if t not in out] + [f"has {t!r}" for t in unwanted if t in out]
            check(name, (got, wrong), (code, []))
            if (got, wrong) != (code, []):
                print("     | " + out.replace("\n", "\n     | "))

print(f"\n{failures} failed" if failures else "\nall passed")
sys.exit(1 if failures else 0)
