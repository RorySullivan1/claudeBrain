import SwiftData
import SwiftUI

struct SavedCountsView: View {
    @Query(sort: \SavedCount.createdAt, order: .reverse) private var savedCounts: [SavedCount]

    var body: some View {
        List(savedCounts) { saved in
            VStack(alignment: .leading) {
                Text(saved.name)
                    .font(.headline)
                Text("\(Counter.label(for: saved.value)), \(saved.createdAt.formatted(date: .abbreviated, time: .shortened))")
                    .foregroundStyle(.secondary)
            }
        }
        .overlay {
            if _savedCounts.fetchError != nil {
                ContentUnavailableView(
                    "Couldn't load your counts",
                    systemImage: "exclamationmark.triangle",
                    description: Text("Close the app and open it again.")
                )
            } else if savedCounts.isEmpty {
                ContentUnavailableView(
                    "No saved counts",
                    systemImage: "list.bullet",
                    description: Text("Count something, then tap Save count.")
                )
            }
        }
        .navigationTitle("Saved counts")
    }
}

#Preview {
    NavigationStack {
        SavedCountsView()
    }
    .modelContainer(for: SavedCount.self, inMemory: true)
}
