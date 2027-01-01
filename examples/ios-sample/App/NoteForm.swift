import SwiftData
import SwiftUI

struct NoteForm: View {
    @Environment(\.dismiss) private var dismiss
    @Environment(\.modelContext) private var context
    @State private var text = ""
    @State private var saveFailed = false

    private var trimmed: String {
        text.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    var body: some View {
        NavigationStack {
            Form {
                TextField("Note", text: $text)
                    .accessibilityIdentifier("note-text")
            }
            .navigationTitle("New note")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save", action: save)
                        .disabled(trimmed.isEmpty)
                }
            }
            .alert("Your note wasn't saved", isPresented: $saveFailed) {
            } message: {
                Text("Try again. If it keeps happening, check that the phone has free space.")
            }
        }
    }

    private func save() {
        context.insert(Note(text: trimmed))
        do {
            try context.save()
            dismiss()
        } catch {
            context.rollback()
            saveFailed = true
        }
    }
}
