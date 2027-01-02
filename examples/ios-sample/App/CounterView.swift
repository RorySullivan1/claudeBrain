import SwiftUI

struct CounterView: View {
    @State private var counter = Counter()
    /// 0 means no goal is set.
    @AppStorage("goal") private var goalTarget = 0
    @State private var isSettingGoal = false

    var body: some View {
        VStack(spacing: 24) {
            Text(counter.label)
                .font(.largeTitle)
                .accessibilityIdentifier("count")
            if let goal = Goal(target: goalTarget) {
                goalProgress(goal)
            }
            Button("Tap me") {
                counter.increment()
            }
            .buttonStyle(.borderedProminent)
            Button(goalTarget > 0 ? "Change goal" : "Set goal") {
                isSettingGoal = true
            }
            .buttonStyle(.bordered)
            .controlSize(.large)
        }
        .padding()
        .sheet(isPresented: $isSettingGoal) {
            GoalForm(target: $goalTarget)
        }
    }

    private func goalProgress(_ goal: Goal) -> some View {
        VStack(spacing: 8) {
            if goal.isReached(by: counter.value) {
                Image(systemName: "checkmark.circle.fill")
                    .font(.largeTitle)
                    .foregroundStyle(.tint)
                    .accessibilityHidden(true)
            }
            Text(goal.status(for: counter.value))
                .font(.title2)
                .accessibilityIdentifier("goal-status")
            Text("Goal: \(goal.target)")
                .foregroundStyle(.secondary)
                .accessibilityIdentifier("goal-target")
        }
        .multilineTextAlignment(.center)
    }
}

#Preview {
    CounterView()
}
