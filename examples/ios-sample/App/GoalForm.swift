import SwiftUI

struct GoalForm: View {
    @Environment(\.dismiss) private var dismiss
    @Binding var target: Int
    @State private var text = ""

    var body: some View {
        NavigationStack {
            Form {
                TextField("Number of taps", text: $text)
                    .keyboardType(.numberPad)
                    .accessibilityIdentifier("goal-field")
            }
            .navigationTitle("Goal")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") { dismiss() }
                }
                ToolbarItem(placement: .confirmationAction) {
                    Button("Save", action: save)
                        .disabled(Goal(text: text) == nil)
                }
            }
        }
    }

    private func save() {
        guard let goal = Goal(text: text) else { return }
        target = goal.target
        dismiss()
    }
}

#Preview {
    GoalForm(target: .constant(0))
}
