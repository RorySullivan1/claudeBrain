import SwiftUI

struct CounterView: View {
    @State private var counter = Counter()

    var body: some View {
        VStack(spacing: 24) {
            Text(counter.label)
                .font(.largeTitle)
                .accessibilityIdentifier("count")
            if let message = counter.message {
                Text(message)
                    .accessibilityIdentifier("message")
            }
            Button("Tap me") {
                counter.increment()
            }
            .buttonStyle(.borderedProminent)
        }
        .padding()
    }
}

#Preview {
    CounterView()
}
