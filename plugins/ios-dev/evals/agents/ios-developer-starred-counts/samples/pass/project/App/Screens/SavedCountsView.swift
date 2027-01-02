import SwiftData
import SwiftUI

struct SavedCountsView: View {
    @Environment(\.modelContext) private var context
    @Query(sort: \SavedCount.savedAt, order: .reverse) private var counts: [SavedCount]
    @State private var starFailed = false

    private var ordered: [SavedCount] {
        starredFirst(counts, isStarred: \.isStarred)
    }

    var body: some View {
        List {
            ForEach(ordered) { count in
                HStack {
                    VStack(alignment: .leading) {
                        Text(count.name)
                            .font(.headline)
                        Text(count.savedAt, style: .date)
                            .font(.subheadline)
                            .foregroundStyle(.secondary)
                    }
                    Spacer()
                    Text("\(count.value)")
                        .font(.title2)
                    Button(
                        count.isStarred ? "Remove star from \(count.name)" : "Star \(count.name)",
                        systemImage: count.isStarred ? "star.fill" : "star"
                    ) {
                        toggleStar(count)
                    }
                    .labelStyle(.iconOnly)
                    .buttonStyle(.borderless)
                    .frame(minWidth: 44, minHeight: 44)
                }
            }
            .onDelete(perform: delete)
        }
        .overlay {
            if counts.isEmpty {
                ContentUnavailableView("No saved counts yet", systemImage: "number")
            }
        }
        .navigationTitle("Saved counts")
        .alert("Your star wasn't saved", isPresented: $starFailed) {
        } message: {
            Text("Try again. If it keeps happening, check that the phone has free space.")
        }
    }

    private func toggleStar(_ count: SavedCount) {
        count.isStarred.toggle()
        do {
            try context.save()
        } catch {
            context.rollback()
            starFailed = true
        }
    }

    private func delete(at offsets: IndexSet) {
        for index in offsets {
            context.delete(ordered[index])
        }
        try? context.save()
    }
}
