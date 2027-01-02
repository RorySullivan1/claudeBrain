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
                .controlSize(.large)
                Button("Save count") {
                    isSaving = true
                }
                .controlSize(.large)
                .disabled(counter.value == 0)
            }
            .padding()
            .navigationTitle("Tally")
            .toolbar {
                NavigationLink("Saved counts") {
                    SavedCountsView()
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
