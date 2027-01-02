---
name: expo-development
description: >-
  Load before creating, changing or building an Expo or React Native phone app with no Mac, even
  one small screen. Use on "one app for iPhone and Android", "start the Expo app".
---

# Expo development

**Routes to:** `ios-app-planning`, `ios-cloud-build`

Make an iPhone app in TypeScript, from Windows or a cloud session, and prove it on a GitHub Mac. Most
mistakes can be found before the Mac is needed, which matters because its build is slow.

**Checked with** Expo SDK 58 on 2027-01-02. Expo changes several times a year, so its own pages win over
this skill. Nothing here builds or tests Android.

## Principles

- **Look it up, don't remember it.** In the app's folder, `npx @expo/agent-cli docs:search "sqlite"` finds
  the pages for its exact Expo version. Or add `.md` to any `docs.expo.dev` address.
- **Follow the app you are in**, including its `AGENTS.md`. Two of Expo's standard instructions there need a
  Mac: `dev --ios` and `smoke --ios`. Use [the loop](#the-loop) for those. It also suggests `eas build`,
  which needs [an Expo account](#expos-own-build-service).
- **Never edit `ios/` or `android/`.** They are
  [generated from `app.json`](https://docs.expo.dev/workflow/continuous-native-generation/) and git-ignored,
  so a change there is lost. If a repository has them committed, its owner edits them by hand: ask first.
- **Logic lives outside screens**, in plain TypeScript files that a test can reach in a second.
- **Every screen has more than one state.** Decide what it shows when empty, loading and failed.

## Start a new app

Only when the plan says Expo; if there is no plan, `ios-app-planning` comes first. Needs Node 22.13 or later.

```bash
npx create-expo-app@latest my-app --yes      # about half a minute
cd my-app
node scripts/reset-project.js                # asks whether to keep the demo screens; answer n
npx expo install jest-expo jest @types/jest @testing-library/react-native --dev
```

On Windows, write `"--" --dev` in that last line.

Then, before the first screen:

1. **`app.json`:** set `name`, and `ios.bundleIdentifier` to an address the user owns written backwards,
   such as `com.theirname.myapp`. It is hard to change once the app is in the store. Without one, Expo
   makes up `com.anonymous.…`.
2. **`package.json`:** add `"test": "jest"` to `scripts`, and `"jest": { "preset": "jest-expo" }`.
   **`tsconfig.json`:** add `"types": ["jest"]` to `compilerOptions`.
3. **Commit `package-lock.json`.** The Mac installs exactly what it lists.
4. **Tell the user** that Expo also wrote `AGENTS.md` and a `.claude/settings.json` that turns on
   [Expo's own Claude plugin](https://docs.expo.dev/skills/). It is worth keeping, and it is their choice.

Later packages go in with `npx expo install <name>`, never plain `npm install`: it picks the version that
fits this Expo version, and sets the package up in `app.json` if it needs that.

## Writing screens

`src/app/` holds [one file per screen](https://docs.expo.dev/router/basics/notation/), and `_layout.tsx`
says how they are joined. Nothing else goes in that folder, tests included.

| Need | Use |
|---|---|
| Move between screens | [`Stack`, `Link`, `useRouter`](https://docs.expo.dev/router/basics/navigation/) from `expo-router`; `presentation: 'modal'` for a short task |
| Dark mode | [`ThemeProvider` and `useTheme`](https://docs.expo.dev/router/advanced/stack/) from `expo-router`. Never a fixed black or white |
| Records the user makes | [`expo-sqlite`](https://docs.expo.dev/versions/latest/sdk/sqlite/) |
| A password or token | [`expo-secure-store`](https://docs.expo.dev/versions/latest/sdk/securestore/) |
| A phone feature | [Expo's own package](https://docs.expo.dev/versions/latest/) for it, before anyone else's |
| A list that can grow | `FlatList` |

`references/notes-app.md` is a complete small app that ran on a Mac: a list, a form, saved data and all
three kinds of test. Copy its shape for the first screen that saves something.

- **Give every `ScrollView` and `FlatList` `contentInsetAdjustmentBehavior="automatic"`**, and make it the
  first thing on the screen. Without it, iOS draws the title bar over the top of the content. A test here
  passed with its text field half hidden that way; only the screenshot showed it, and a browser doesn't.
- **Saved data outlives your mistakes.** Change a table by adding a new step to the list of migrations, never
  by editing one that has shipped: people who have the app already ran the old one.
- **Reload a list when its screen comes back**, with `useFocusEffect`. `useEffect` runs only once.
- **A failed save keeps what the user typed** and says so, in their words.
- **Names:** a text field needs `accessibilityLabel`, and so does a button that shows only an icon.
- **Secrets:** anything in the app can be read by others, and so can every
  [`EXPO_PUBLIC_` variable](https://docs.expo.dev/guides/environment-variables/). A secret key needs a server.

## The loop

1. **Write the change and its tests.** A rule gets a unit test. A screen gets a screen test. Anything the
   user would call "it works", such as "my note is still there", gets a Maestro flow.
2. **Check it here.** All of this needs no Mac:

   ```bash
   npx tsc --noEmit                   # wrong types and misspelled names
   npx jest                           # rules and screens
   npx expo-doctor                    # package versions and app.json
   npx expo export --platform ios     # everything the app imports exists; writes dist/, which is ignored
   ```

   If `tsc` can't find the types for a `.css` file in a new project, start `npx expo start` once and stop it:
   that writes the missing `expo-env.d.ts`.
3. **Look at it in a browser** if the screen's layout matters: [a rough preview](#a-rough-preview).
4. **Push, and read the Mac run** as `ios-cloud-build` describes, from its step 3. `read_run.py` reads these
   runs too: build errors, each flow by name, and the screenshots. Open every screenshot.
5. **Report** what ran in the iPhone simulator, and say that Android wasn't built.

**A package with native code, or a change to `app.json`, is only proven by the Mac.** The checks above use
stand-ins for the phone's own features, so they pass even if the real one fails.

### The Mac build

The workflow is `assets/expo-ios-build.yml`. Install it by following
`${CLAUDE_PLUGIN_ROOT}/commands/install-ios-build.md`, which covers Expo apps, after telling the user what it
does and costs. It makes the Xcode project, builds the app, and runs the flows in `.maestro/`.

**A run takes 20 to 26 minutes**, measured on a two-screen app on 2027-01-02. That is free in a public
repository. In a private one it is about $1.25 to $1.60 [once the plan's included minutes are
spent](https://docs.github.com/en/billing/reference/actions-runner-pricing), so put several changes in one push.
It uses Apple silicon Macs. An Intel Mac was still building after 41 minutes, so if no Apple silicon Mac is free,
wait instead of changing `IOS_RUNNER`.

### Testing by using the app

[Maestro](https://docs.maestro.dev/) taps and types in the real app. One file in `.maestro/` is one task:

```yaml
appId: com.theirname.myapp        # the same as ios.bundleIdentifier
name: A saved note is still there after a restart
---
- launchApp:
    clearState: true
- extendedWaitUntil:
    visible: "No notes yet"
    timeout: 120000
- tapOn: "Add note"
- tapOn:
    id: "note-text"
- inputText: "Buy milk"
- tapOn: "Save note"
- killApp
- launchApp
- extendedWaitUntil:
    visible: "Buy milk"
    timeout: 120000
- takeScreenshot: After a restart
```

`id` is the `testID` in the code. Text matches the whole label as a
[regular expression](https://docs.maestro.dev/reference/selectors). Start with `clearState`, or the last
run's data is still there. After each `launchApp`, use `extendedWaitUntil`: `assertVisible` [gives up after
about 7 seconds](https://docs.maestro.dev/reference/commands-available/extendedwaituntil), and the first
start on GitHub's Mac takes longer. Take a screenshot of each screen you changed.

### A rough preview

The same code can run as a web page, so you can see a screen in seconds. It shows layout and wording. Buttons,
titles and fonts look different on an iPhone, so never show it to the user as the iPhone app.

Run `npx expo export --platform web` with `"web": { "output": "single" }` in
`app.json`, serve the `dist` folder it writes, and take the picture with a headless browser at 402 by 874. Two traps:

- `expo-sqlite` needs [extra setup for the web](https://docs.expo.dev/versions/latest/sdk/sqlite/#web-setup),
  and `withExclusiveTransactionAsync` doesn't exist there.
- React Native's `Alert` shows nothing in a browser.

If the app has no web version, don't commit that setup.

## On a real phone

None of this has been tried with this plugin. Say so, and open the page before you promise it.

- **Expo Go**, a free app from Expo, can open a project from the user's own computer. On an iPhone, Expo's
  pages disagree about it: [one](https://docs.expo.dev/troubleshooting/expo-go-version-mismatch/) says to get
  it from the App Store for the latest Expo version, and
  [another](https://docs.expo.dev/get-started/set-up-your-environment/) says it takes a paid Apple account.
- Anything else on an iPhone needs [the paid account](https://docs.expo.dev/build/setup/). An Android phone
  needs none.

## Expo's own build service

[Expo Build](https://docs.expo.dev/build/introduction/) (`eas build`) is the alternative to GitHub's Mac. Its
[free plan](https://expo.dev/pricing) lists 15 iOS builds and a low-priority queue, and [a simulator build
needs no Apple account](https://docs.expo.dev/build-reference/simulators/). It needs an Expo account and a
[token](https://docs.expo.dev/accounts/programmatic-access/) kept as a secret, and hasn't been tried with this
plugin. Offer it when the repository is private and Mac minutes cost too much, or there is no GitHub.

## Watch out

1. **Passing here, failing on the Mac.** See above: only the Mac has the real native code.
2. **Old advice.** `expo-cli`, "ejecting" and "the managed workflow" are gone, and examples that import from
   `@react-navigation/native` predate SDK 56.
3. **A version bump in passing.** Moving to a new Expo version changes React Native too. Do it on its own, with
   [Expo's guide](https://docs.expo.dev/workflow/upgrading-expo-sdk-walkthrough/).
4. **"It works on Android too."** It probably does, and nothing here has checked.

## Out of scope

- Choosing the stack: `ios-app-planning`. Waiting for and reading Mac runs: `ios-cloud-build`.
- Android builds and releases, signing, TestFlight, the App Store and over-the-air updates.
- Backends, sign-in, push notifications and purchases.
