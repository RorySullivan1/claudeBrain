import SwiftData
import SwiftUI

struct SavedCountsView: View {
    @Environment(\.modelContext) private var context
    @Query(sort: [SortDescriptor(\SavedCount.isStarred, order: .reverse), SortDescriptor(\SavedCount.savedAt, order: .reverse)]) private var counts: [SavedCount]

    var body: some View {
        List {
            ForEach(counts) { count in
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
                    StarButton(isOn: count.isStarred) {
                        count.isStarred.toggle()
                        try? context.save()
                    }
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
    }

    private func delete(at offsets: IndexSet) {
        for index in offsets {
            context.delete(counts[index])
        }
        try? context.save()
    }
}
