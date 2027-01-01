import SwiftUI

struct CounterView: View {
    @State private var counter = Counter()
    @State private var isSaving = false

    var body: some View {
        NavigationStack {
            VStack(spacing: 24) {
                Text(counter.label)
                    .font(.largeTitle)
                    .accessibilityIdentifier("count")
                Button("Tap me") {
                    counter.increment()
                }
                .buttonStyle(.borderedProminent)
                Button("Save count") {
                    isSaving = true
                }
                .buttonStyle(.bordered)
                .disabled(counter.value == 0)
            }
            .controlSize(.large)
            .padding()
            .toolbar {
                ToolbarItem(placement: .topBarTrailing) {
                    NavigationLink("Saved counts") {
                        SavedCountsView()
                    }
                }
            }
            .sheet(isPresented: $isSaving) {
                SaveCountForm(value: counter.value) {
                    counter.reset()
                }
            }
        }
    }
}

#Preview {
    CounterView()
        .modelContainer(for: SavedCount.self, inMemory: true)
}
