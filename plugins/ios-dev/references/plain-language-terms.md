# Apple's terms in plain language

For explaining iOS words to someone who has never built an app. Each entry says what the thing is, why it
matters and when it comes up. The linked page is the source: if it disagrees, follow it.

**Look up one term, don't read the file.** Every entry is one line:
`grep -i '^- \*\*[^*]*provisioning' "${CLAUDE_PLUGIN_ROOT}/references/plain-language-terms.md"`

**How to use an entry**

- Explain a term when it first affects the user: something they must decide, pay for, or read in a result.
- Fit it to their app, in one sentence of your own, inside the answer. Don't paste the entry or add a glossary.
- If they don't need the word, leave it out. "The tests passed" beats a lesson on schemes.
- Explain a term once, and not at all to someone who already uses it correctly.

Words in *italics* have their own entry.

## Writing the app

- **Swift**: Apple's programming language, [used for apps on all its devices](https://developer.apple.com/swift/). An iPhone app made with *SwiftUI* is written in it. It comes up in every code change and error message.
- **Framework**: A set of ready-made code that [does a particular job for an app](https://developer.apple.com/library/archive/documentation/MacOSX/Conceptual/BPFrameworks/Concepts/WhatAreFrameworks.html), such as drawing screens or reading health data. Using Apple's saves writing that code yourself. A file names the ones it uses at the top, on lines that start with `import`.
- **SwiftUI**: Apple's toolkit for [building an app's screens](https://developer.apple.com/documentation/swiftui) in *Swift*. The code describes what each screen should show, and SwiftUI draws it. It comes up when choosing how to build the app, and in every change to a screen.
- **View**: One [piece of a screen](https://developer.apple.com/documentation/swiftui/view) in *SwiftUI*, such as a button, a label or the whole page. Big views are made of small ones, so one piece can change without touching the rest. It comes up whenever something on screen is added or moved.
- **Modifier**: A setting attached to a *view* that [changes how it looks or behaves](https://developer.apple.com/documentation/swiftui/configuring-views), such as its colour. Most visual tweaks are a modifier added or changed. A misspelled one is found only by the Mac build.
- **UIKit**: Apple's [older toolkit for building screens](https://developer.apple.com/documentation/uikit), from before *SwiftUI*. The two can be mixed in one app. It comes up in existing apps and in older examples online.
- **SwiftData**: Apple's way to [save an app's information on the phone](https://developer.apple.com/documentation/swiftdata), so it is still there next time the app opens. It needs iOS 17 or later. It comes up as soon as the app has something to remember.
- **React Native**: A toolkit for [building iPhone and Android apps in JavaScript](https://reactnative.dev/), made by Meta and not by Apple. One set of code can serve both kinds of phone. It comes up when an app needs Android too.
- **Expo**: A free set of tools [built on top of *React Native*](https://docs.expo.dev/core-concepts/) that handles much of the setup. It comes up when an app needs both iPhone and Android.
- **Swift package**: A bundle of [reusable code that an app can add](https://developer.apple.com/documentation/xcode/swift-packages), often written by someone else. It saves work, but the app then depends on it. It comes up when an app needs something Apple doesn't provide.
- **CocoaPods, Podfile**: An [older way to add other people's code](https://cocoapods.org/) to an app, listed in a file called `Podfile`. Its public library [stopped taking updates in December 2026](https://blog.cocoapods.org/CocoaPods-Specs-Repo/), so new apps should use a *Swift package*. It comes up in older projects, which this plugin's build workflow can't build.
- **Accessibility identifier**: A hidden name for something on screen, so [a test can find it](https://developer.apple.com/documentation/swiftui/view/accessibilityidentifier(_:)). Users never see it, and it stays the same when the visible words change. It comes up when a *UI test* has to tap or read something.

## The project's files

- **Xcode**: Apple's [program for building iPhone apps](https://developer.apple.com/documentation/xcode). It runs only on a Mac, which is why this plugin borrows one from GitHub. Its version matters, because a newer one can reject code that an older one accepted.
- **xcodebuild**: *Xcode* [without its window](https://developer.apple.com/library/archive/technotes/tn2339/_index.html), run by typing a command. A borrowed Mac has nobody to click buttons, so the build uses this. It comes up in build logs.
- **Xcode project, `.xcodeproj`**: The folder that [records what the app is made of](https://developer.apple.com/documentation/xcode/managing-multiple-projects-and-their-dependencies): its code, pictures and settings. A file missing from it is left out of the app. It comes up when a new file seems to be ignored.
- **XcodeGen, `project.yml`**: A free tool, not made by Apple, that [writes the *Xcode project* from a short text file](https://github.com/yonaskolb/XcodeGen). That file, `project.yml`, can be edited without a Mac. It comes up when the app gains a new part or a setting changes.
- **Workspace, `.xcworkspace`**: A container that [holds several *Xcode projects*](https://developer.apple.com/documentation/xcode/managing-multiple-projects-and-their-dependencies) so they can be built together. A small app rarely needs one. It comes up in larger or older apps.
- **Target**: One [thing that the project builds](https://developer.apple.com/documentation/xcode/configuring-a-new-target-in-your-project), such as the app, its tests or a *widget*. Each has its own files and settings, so a file in the wrong target isn't built where it is needed. It comes up when tests or a widget are added.
- **Scheme**: A named recipe that says [which *targets* to build and test, and how](https://developer.apple.com/documentation/xcode/customizing-the-build-schemes-for-a-project). The build needs to know which to use, and most small apps have one. It comes up when a project has several and the build can't choose.
- **Bundle ID**: The app's [unique name inside Apple's systems](https://developer.apple.com/documentation/bundleresources/information-property-list/cfbundleidentifier), such as `com.yourname.plants`; users don't see it. It can't be changed after the first upload to *App Store Connect*, so pick it with care. It comes up when the project is created and again before publishing.
- **Info.plist**: A file of [facts about the app that the phone reads](https://developer.apple.com/documentation/bundleresources/information-property-list), such as its name and version. *Xcode* usually writes it. It comes up when the app asks for something private, which needs a *purpose string*.
- **Deployment target**: The [oldest iOS version the app runs on](https://developer.apple.com/documentation/bundleresources/information-property-list/minimumosversion). A lower one reaches more phones, but rules out Apple's newer features. It comes up when the project is created, or when a feature needs a newer iOS.

## Building and testing

- **Runner**: A computer that [GitHub lends for a few minutes](https://docs.github.com/en/actions/concepts/runners/github-hosted-runners) to do a job, then takes back. A Mac runner stands in for the Mac you don't have. It comes up when a build waits in a queue, or costs money in a private repository.
- **Workflow**: A file in the repository that tells GitHub [what to do and when](https://docs.github.com/en/actions/concepts/workflows-and-actions/workflows), such as "build the app for every pull request". It is how a build starts without anyone pressing a button. It comes up when the Mac build is first set up.
- **Apple silicon, Intel**: The two kinds of chip in Macs: [Apple's own, used since late 2020](https://support.apple.com/en-us/116943), and the older Intel ones. Either can build an app, though Apple silicon was faster in our tests. It comes up when choosing which Mac to borrow.
- **Simulator**: A [pretend iPhone that runs on a Mac](https://developer.apple.com/documentation/xcode/running-your-app-on-simulated-or-physical-devices), used to try the app and take pictures of it. It needs no phone and no Apple account, but some hardware, such as the camera, may not work in it. It comes up in every test result, because "works in the simulator" is not yet "works on an iPhone".
- **Unit test**: A small check of [one piece of the app's logic](https://developer.apple.com/documentation/xcode/testing), such as "three taps count as 3". It is quick, and catches a later change that breaks something. It comes up with every change to how the app works things out.
- **UI test**: A check that [uses the app as a person would](https://developer.apple.com/documentation/xcuiautomation), tapping buttons and reading the screen. It shows that the parts work together, and it takes the screenshots. It is slower than a *unit test*, so there are fewer of them.
- **XCTest, Swift Testing**: Apple's two toolkits for writing tests, [the older one](https://developer.apple.com/documentation/xctest) and [the newer one](https://developer.apple.com/documentation/testing). They do the same job, and an app can use both. The names come up in test files and failure messages.
- **Test results, `.xcresult`**: The file in which *Xcode* [records what passed, what failed and any screenshots](https://developer.apple.com/documentation/xcode/running-tests-and-interpreting-results). Only a Mac can open it, so the *workflow* turns it into a report that can be read anywhere. It comes up only if that step fails.

## What the phone offers

- **Capability**: An Apple service that is [switched on for an app](https://developer.apple.com/documentation/xcode/capabilities), such as iCloud or *push notifications*. Some work [only with the paid account](https://developer.apple.com/help/account/reference/supported-capabilities-ios). It comes up when a planned feature needs one.
- **Entitlement**: The [permission slip built into the app](https://developer.apple.com/documentation/bundleresources/entitlements) that lets it use a protected service. Switching on a *capability* usually adds it. It comes up when a feature fails although the code looks right, because the slip is missing.
- **Purpose string**: The sentence a user sees when the app [asks to use something private](https://developer.apple.com/documentation/uikit/requesting-access-to-protected-resources), such as their location. You write it, and without it the request fails and the app may crash. It comes up with the camera, location, health data and similar.
- **Local notification**: An alert that [the app schedules on the phone itself](https://developer.apple.com/documentation/usernotifications/scheduling-a-notification-locally-from-your-app), such as a daily reminder. It needs no server and no paid account. It comes up when the app should remind someone at a set time or place.
- **Push notification, APNs**: An alert that [starts on a server and reaches the phone through Apple](https://developer.apple.com/documentation/usernotifications), whose delivery service is called APNs. It is for news the phone can't know by itself, such as a new message. It needs a server and the paid account, so it comes up when planning.
- **Widget, WidgetKit**: A small panel that [shows a bit of the app on the Home Screen or Lock Screen](https://developer.apple.com/documentation/widgetkit). WidgetKit is the *framework* that makes them. It comes up when people should see something without opening the app.
- **HealthKit**: The way an app [reads and saves data in the phone's Health app](https://developer.apple.com/documentation/healthkit), if the user agrees. It covers steps, sleep, weight and more. It comes up for anything about health or fitness.
- **iCloud, CloudKit**: iCloud is Apple's online storage, and CloudKit is how an app [keeps its data there](https://developer.apple.com/documentation/cloudkit). It lets one person see the same data on all their Apple devices without you running a server. It needs the paid account, so it comes up when planning.
- **Sign in with Apple**: A button that lets people [use their Apple account to sign in to your app](https://developer.apple.com/documentation/signinwithapple), with no new password. It needs the paid account. It comes up when the app has user accounts.
- **In-app purchase, StoreKit**: Selling extras or subscriptions [inside the app, through Apple](https://developer.apple.com/documentation/storekit). StoreKit is the *framework* for it. It needs the paid account, so it comes up as soon as the app is meant to earn money.
- **NFC, Core NFC**: A way to [read a small tag by holding the phone close to it](https://developer.apple.com/documentation/corenfc), such as a sticker on a museum exhibit. It needs the paid account and a real iPhone to test. It comes up when the app should react to a physical object.
- **WebKit**: The [engine inside Safari](https://webkit.org/) that displays web pages. Its limits decide what a web page can do on an iPhone. It comes up when choosing between a web page and an app.
- **Home Screen web app**: A web page that [someone has added to their Home Screen](https://webkit.org/blog/13878/web-push-for-web-apps-on-ios-and-ipados/), so it opens like an app. It can send notifications and needs no App Store. It comes up when a web page might do the job.

## Getting it onto real phones

- **Apple Account, developer account**: An Apple Account, once called an Apple ID, is the login for all of Apple's services. It becomes a [developer account](https://developer.apple.com/help/account/basics/about-your-developer-account/) when it is used to build apps, which is free but limited. It comes up when the app has to leave the *simulator*.
- **Apple Developer Program**: Apple's [paid membership for app makers, 99 USD a year](https://developer.apple.com/help/account/membership/program-enrollment/). It is needed for *TestFlight*, the App Store and some *capabilities*, and it is the "paid account" in this file. Building and testing in the *simulator* doesn't need it.
- **Code signing**: A seal on the app that proves [who made it and that nobody has changed it](https://support.apple.com/guide/security/app-code-signing-process-sec7c917bf14/web). A real iPhone refuses an app without one. It comes up when moving from the *simulator* to a phone.
- **Certificate**: The [digital ID that *code signing* uses](https://developer.apple.com/documentation/xcode/sharing-your-teams-signing-certificates) to show that an app comes from you. Anyone who gets a copy and its password can sign apps in your name, so it must never go in the repository. It comes up when signing is set up.
- **App ID**: Apple's [record of your app](https://developer.apple.com/help/account/identifiers/register-an-app-id/), made from its *bundle ID* and a code for your account. It lists the *capabilities* the app may use. It comes up when signing is set up; it is not the login once called an Apple ID.
- **Provisioning profile**: A file that ties together [the app, who made it and the phones it may run on](https://developer.apple.com/help/account/provisioning-profiles/create-a-development-provisioning-profile/). A real iPhone won't open a test app without a valid one, and with a free account it [expires after 7 days](https://developer.apple.com/help/account/basics/about-your-developer-account/). It comes up in signing errors.
- **TestFlight**: Apple's way to [let people try an app before it is published](https://developer.apple.com/help/app-store-connect/test-a-beta-version/testflight-overview/), on their own phones. Each version can be tested for up to 90 days. It needs the paid account, and is the way onto a real iPhone if you have no Mac.
- **App Store Connect**: Apple's [website for managing your apps](https://developer.apple.com/help/glossary/): uploads, *TestFlight*, the store page and sales. It opens with the paid account. It comes up when the app is ready for testers or the store.
- **App Review, App Review Guidelines**: Apple's [check of every app before it is published](https://developer.apple.com/distribute/app-review/), against [its published rules](https://developer.apple.com/app-store/review/guidelines/). An app that breaks a rule is sent back with the reason. It comes up when planning, because some ideas, such as a copy of a website, are likely to be refused.
