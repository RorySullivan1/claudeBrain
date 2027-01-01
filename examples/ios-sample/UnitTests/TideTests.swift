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
