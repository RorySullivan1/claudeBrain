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
