# Loading data from the internet

Needs iOS 17. The code here built and passed its tests on a Mac with Xcode 26.6 on 2027-01-01.

## Client

Plain Swift, with no SwiftUI. `send` can be replaced, so tests never touch the network:

```swift
import Foundation

struct Tide: Decodable, Identifiable, Sendable {
    let id: Int
    let place: String
    let metres: Double
}

struct TideClient: Sendable {
    var send: @Sendable (URLRequest) async throws -> (Data, URLResponse) = {
        try await URLSession.shared.data(for: $0)
    }

    func tides() async throws -> [Tide] {
        guard let url = URL(string: "https://example.com/tides.json") else {
            throw URLError(.badURL)
        }
        let (data, response) = try await send(URLRequest(url: url, timeoutInterval: 15))
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
        return try JSONDecoder().decode([Tide].self, from: data)
    }
}
```

- Get a real response first, with `curl`, and write the `Decodable` type from it. Make a field optional only if
  it can really be missing.
- Dates and `snake_case` names need `decoder.dateDecodingStrategy` and `decoder.keyDecodingStrategy`.

## Model

One `phase` can't be loading and failed at once, which three separate flags can:

```swift
import Foundation
import Observation

@MainActor
@Observable
final class TideList {
    enum Phase {
        case loading
        case loaded([Tide])
        case failed(String)
    }

    private(set) var phase = Phase.loading
    private let client: TideClient

    init(client: TideClient = TideClient()) {
        self.client = client
    }

    func load() async {
        do {
            phase = .loaded(try await client.tides())
        } catch is CancellationError {
            // The screen closed. Nothing to tell anyone.
        } catch let error as URLError where error.code == .cancelled {
            // The same, reported by URLSession.
        } catch let error as URLError where error.code == .notConnectedToInternet {
            phase = .failed("You're offline. Connect to the internet and try again.")
        } catch {
            phase = .failed("The tide times didn't load. Try again in a moment.")
        }
    }
}
```

A failed refresh here replaces the list with the message. If old results are still useful, keep them on screen and
show the message above them.

## Screen

```swift
import SwiftUI

struct TideListView: View {
    @State private var list = TideList()

    var body: some View {
        Group {
            switch list.phase {
            case .loading:
                ProgressView("Loading tide times")
            case .loaded(let tides) where tides.isEmpty:
                ContentUnavailableView("No tides today", systemImage: "water.waves")
            case .loaded(let tides):
                List(tides) { tide in
                    LabeledContent(tide.place, value: tide.metres, format: .number)
                }
                .refreshable { await list.load() }
            case .failed(let message):
                ContentUnavailableView {
                    Label("Couldn't load", systemImage: "exclamationmark.triangle")
                } description: {
                    Text(message)
                } actions: {
                    Button("Try again") {
                        Task { await list.load() }
                    }
                }
            }
        }
        .task { await list.load() }
    }
}
```

`.task` runs again each time the view reappears. If that is wasteful, return early when the data is already
loaded.

## Test

```swift
import Foundation
import Testing
@testable import SampleApp

private func client(status: Int, body: String) -> TideClient {
    TideClient { request in
        let response = HTTPURLResponse(
            url: request.url!, statusCode: status, httpVersion: nil, headerFields: nil
        )!
        return (Data(body.utf8), response)
    }
}

@Test func tidesAreDecoded() async throws {
    let body = #"[{"id": 1, "place": "Whitby", "metres": 5.2}]"#
    let tides = try await client(status: 200, body: body).tides()
    #expect(tides.map(\.place) == ["Whitby"])
}

@Test func aServerErrorIsAnError() async {
    await #expect(throws: URLError.self) {
        try await client(status: 500, body: "[]").tides()
    }
}

@MainActor
@Test func aServerErrorShowsAMessage() async {
    let list = TideList(client: client(status: 500, body: "[]"))
    await list.load()
    guard case .failed = list.phase else {
        Issue.record("Expected a failure, got \(list.phase)")
        return
    }
}
```

## Keeping it for later

If the app must work with no signal, save what was loaded in SwiftData (`saving-data.md` in this folder), show
that first, then refresh. Don't rely on `URLSession`'s cache for it: [iOS may empty it](https://developer.apple.com/documentation/foundation/urlcache).
