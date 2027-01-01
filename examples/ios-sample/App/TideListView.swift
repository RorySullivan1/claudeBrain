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
