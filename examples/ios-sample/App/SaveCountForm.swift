import SwiftData
import SwiftUI

struct SaveCountForm: View {
    let value: Int
    let onSaved: () -> Void

    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var context
    @State private var name = ""
    @State private var saveFailed = false

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextField("Name, such as Press-ups", text: $name)
                        .accessibilityIdentifier("count-name")
                } footer: {
                    Text("Saving \(Counter.label(for: value)).")
                }
            }
            .navigationTitle("Save count")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save", action: save)
                        .disabled(CountName.cleaned(name) == nil)
                }
            }
            .alert("Your count wasn't saved", isPresented: $saveFailed) {
            } message: {
                Text("Try again. If it keeps happening, check that the phone has free space.")
            }
        }
    }

    private func save() {
        guard let cleaned = CountName.cleaned(name) else { return }
        context.insert(SavedCount(name: cleaned, value: value))
        do {
            try context.save()
            onSaved()
            dismiss()
        } catch {
            context.rollback()
            saveFailed = true
        }
    }
}

#Preview {
    SaveCountForm(value: 12) {}
        .modelContainer(for: SavedCount.self, inMemory: true)
}
