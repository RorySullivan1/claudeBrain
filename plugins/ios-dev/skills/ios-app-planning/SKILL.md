---
name: ios-app-planning
description: >-
  Load before planning or starting an iPhone app, or answering "SwiftUI or React Native?": picks
  the stack and writes a short plan. Use on "I have an idea for an app", "do I need an app".
---

# iOS app planning

**Routes to:** `ios-cloud-build`, `swiftui-development`

Turn an app idea into one stack and a one-page plan. The user may never have built an app, so you make the
technical choice and explain it; they correct the facts about their idea.

## Principles

- **The idea decides, not the fashion.** Every reason you give must point at something this app does.
- **One pick, one reason, one trade-off.** Don't hand a beginner a comparison table to judge.
- **A web page is a real answer.** It is cheaper to make, needs no review, and works on every phone.
- **Plain words.** Explain a term the first time you use it: "SwiftUI, Apple's own toolkit for building
  screens". Before you explain an Apple term, search
  `${CLAUDE_PLUGIN_ROOT}/references/plain-language-terms.md` for it; its first lines say how.
- **Say what is unproven.** See [Expo](#expo-is-unproven-here).

## 1. Learn the four facts

Take what the user has already said, then ask only for what is missing, in one message, with your guess
beside each question so they can just say yes.

1. **What does someone do with it?** The one thing they open it for, and how often.
2. **What must the phone itself do?** Camera, location, notifications, health data, widgets, Bluetooth,
   working with no signal.
3. **Is Android needed?** Now, later, or never. "It would be nice" is later.
4. **Do people share data or sign in?** If each person's data can stay on their own phone, the app needs no
   backend (a server that stores data for many users).

If they don't know, assume iPhone only and data on the phone, and write both in the plan as assumptions.
Don't ask about frameworks, databases or iOS versions. If the idea hangs on something they may not have,
such as an Apple Watch or an existing website, ask about that too.

If the iPhone or a well-known app may already do this, look it up and say so first. If it does the job,
suggest trying it, and write no plan unless they still want their own.

If the repository already holds an app, its stack is the answer. Don't suggest a rewrite unless the user
asks for one.

## 2. Pick, taking the first line that fits

1. **Web page:** [Safari can do all of it](#when-a-web-page-does-the-job-better), and people can live with
   opening a page. That covers information, links and catalogues, and also sign-ups and shared lists used
   now and then.
2. **SwiftUI:** Android isn't needed now or soon, or the app is built around something Apple-only, such as
   the Health app or Apple Watch.
3. **Expo:** the app needs the phone's own features, such as working all day with no signal, and Android is
   needed now or soon after. Unproven here, so it takes the user's agreement.

If the user wants an app although a web page would do, tell them once, then use lines 2 and 3. An app that
is only a website is different: Apple may refuse it, so say that plainly.

A backend doesn't change the pick, since all three can talk to one. Write in the plan that one is needed and
why, and leave the choice of service for later.

### What each one gives and costs

| | Web page | SwiftUI | Expo (React Native) |
|---|---|---|---|
| Written in | HTML, CSS, JavaScript | Swift | JavaScript or TypeScript |
| Runs on | Any phone or computer | [Apple devices only](https://developer.apple.com/documentation/swiftui) | [iPhone, Android and web](https://docs.expo.dev/core-concepts/) |
| Phone features | What Safari allows, below | All of Apple's | [Many ready made](https://docs.expo.dev/versions/latest/), including [widgets](https://docs.expo.dev/versions/latest/sdk/widgets/); the rest through add-ons or [your own Swift](https://docs.expo.dev/modules/overview/) |
| Saves data on the phone | Yes, with a limit, below | [SwiftData](https://developer.apple.com/documentation/swiftdata), iOS 17 and later | [SQLite](https://docs.expo.dev/versions/latest/sdk/sqlite/) and others |
| Main cost | No App Store listing | Android means writing a second app | A layer between the app and Apple's features, and its updates to keep up with |
| In this plugin | Not covered | Built and tested by `ios-cloud-build` | Unproven |

## When a web page does the job better

Apple says an app should ["elevate it beyond a repackaged
website"](https://developer.apple.com/app-store/review/guidelines/#minimum-functionality) (guideline 4.2),
and that apart from catalogues, apps shouldn't mainly be marketing, web clippings or a collection of links
(4.2.2). Wrapping an existing site in an app risks rejection. Say so before any work starts, and say what
would make it a real app if there is something: working offline, the camera, a widget.

Don't undersell the web. A page the user adds to their Home Screen can [send
notifications](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/) from iOS 16.4. On an
iPhone that extra step comes first, and some people won't do it, so plan email or text messages as well when
an alert matters. These do need an app:

- **Bluetooth and NFC tags.** [WebKit, Safari's engine, has chosen not to support
  them](https://webkit.org/tracking-prevention/), nor location in the background.
- **Widgets and the Health app.** Apple offers these to apps, through
  [WidgetKit](https://developer.apple.com/documentation/widgetkit) and
  [HealthKit](https://developer.apple.com/documentation/healthkit).
- **Work that would hurt to lose.** A page can work offline, but the phone [may clear a site's stored
  data](https://webkit.org/blog/14403/updates-to-storage-policy/) when space runs short. A day's photos and
  notes made with no signal belong in an app.
- **Data that must last on the phone.** Safari [deletes what a site's scripts
  stored](https://webkit.org/tracking-prevention/) after 7 days without a visit. A page on the Home Screen
  is exempt from that rule.

This plugin builds iPhone apps. If the answer is a web page, write the plan as usual, with the page's
sections as its screens, and stop there; the page itself is ordinary web work.

## Expo is unproven here

Nobody has yet built an Expo app with this plugin from a machine without a Mac. Expo's documentation says [a
simulator build needs no Apple account](https://docs.expo.dev/build-reference/simulators/), but [claudeBrain
issue 170](https://github.com/RorySullivan1/claudeBrain/issues/170) has to confirm the whole process first.
Until this section changes:

- When Expo fits best, say so, and say in the same breath that it is unproven here. Never describe it as
  working.
- Offer the choice: start in SwiftUI for iPhone now and accept a second app for Android later, or try Expo
  knowing the build may not work. Recommend SwiftUI if iPhone can come first, and Expo if Android users must
  have it at launch.
- Mark it in the plan: `Stack: Expo (unproven)`. Don't set the project up until the user agrees.

## Costs to mention early

Building and testing in the simulator needs no Apple account. Bring up the [Apple Developer Program, 99 USD
a year](https://developer.apple.com/help/account/membership/program-enrollment/), when the plan reaches
something that needs it:

- **Putting it on a real iPhone, even the user's own, without a Mac.** A free account installs apps [through
  Xcode](https://developer.apple.com/help/account/basics/about-your-developer-account), which runs only on a
  Mac, and they stop working after 7 days. The other way is TestFlight, which needs the paid account. If the
  app is just for the user, tell them this before they agree to the plan.
- [The App Store](https://developer.apple.com/help/account/basics/about-your-developer-account).
- [Push notifications, iCloud, Sign in with Apple, in-app purchase or
  NFC](https://developer.apple.com/help/account/reference/supported-capabilities-ios). HealthKit doesn't.
  Nor do reminders that the app schedules on the phone itself, since those aren't push.

If the app is for a team or has a launch date, ask for the date and warn that an organisation's [enrolment
with Apple](https://developer.apple.com/help/account/membership/program-enrollment/) involves extra checks
before anyone can install it. This plugin stops at the simulator for now, so say that getting the app onto
real phones isn't covered yet.

## 3. Check the part that could sink it

Name the one feature the app is pointless without, and open Apple's or Expo's page for it before you promise
it. If a page under `developer.apple.com/documentation` or `docs.expo.dev` comes back empty, add `.md` to
its address. For example, a widget showing health data sounds simple, but [the phone locks that data away
while it is locked](https://developer.apple.com/documentation/healthkit/protecting-user-privacy), so the
number can be out of date. Put a limit like that in your reply and under "Risks" in the plan, and say if
only a real phone can test it.

## 4. Write the plan

Copy `${CLAUDE_PLUGIN_ROOT}/skills/ios-app-planning/assets/app-plan.md` to `docs/app-plan.md` in the user's
project and fill it in. If a plan is already there, update it instead. With no folder for the app, show the
plan in your reply.

- **Screens:** three or fewer for a first version, each with the one thing it does.
- **Data:** every piece of information stored, and whether it stays on the phone. "None" is an answer.
- **Left out:** at least two things the user might expect, so a missing feature is a decision and not a
  surprise. Android goes here if it isn't covered.
- Keep it to one page, with no code and no file layout.

Then tell the user the pick, the reason, the trade-off and what you assumed, and ask if the plan is right
before anything is built. For a SwiftUI app, writing it is `swiftui-development`, and building and
testing it is `ios-cloud-build`.

## Worked example

> "I want an app where my climbing club logs routes at the crag. Most of us have iPhones, a few have Android."

- **Known:** logs routes, outdoors; several people. **Missing:** is there signal, do they share logs, and
  must the Android members have it from the start?
- **Ask:** "Is there usually no signal where you climb? I'd guess so. Should members see each other's
  routes? I'd guess yes. And could the Android members join later? I'd guess yes."
- **They say** yes to all three, with Android this year.
- **Pick:** logging all day with no signal rules out a web page. Android this year points to Expo.
- **Answer:** "Expo fits this best, because it makes one app for iPhone and Android that can save routes
  with no signal. The catch is that I haven't proven I can build Expo apps here yet. The safer start is
  SwiftUI, Apple's own toolkit: the iPhone version works sooner, but Android would be a second app. Since
  iPhone can come first, I'd start with SwiftUI. Sharing routes also needs a server, which we'd choose
  later."

## Watch out

1. **Picking Expo "to keep Android open".** If nobody has asked for Android, that pays a cost now for
   nothing. Record it under "Left out".
2. **Calling every reminder a push notification.** A daily reminder can be scheduled on the phone, with no
   server and no paid account.
3. **Building the plan's wish list.** The first version is the one thing they open the app for.
4. **Old facts.** Expo and Apple's rules change several times a year. Open the linked page before a decision
   rests on it; if it disagrees with this skill, follow the page and tell the user.

## Out of scope

- Writing the app, and setting up its project.
- Choosing a backend service, a database or a sign-in method.
- Games, Android-only apps, and apps for Apple Watch, TV or Vision on their own.
