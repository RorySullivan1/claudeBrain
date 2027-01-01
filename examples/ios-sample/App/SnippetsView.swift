import SwiftUI

@MainActor @Observable final class Settings { var name = "" }

struct NameField: View {
    @Bindable var model: Settings
    var body: some View { TextField("Name", text: $model.name) }
}

struct SnippetsView: View {
    @State private var settings = Settings()
    @AppStorage("sortOrder") private var sortOrder = "newest"
    @State private var asking = false
    var body: some View {
        VStack {
            NameField(model: settings)
            Text(sortOrder).foregroundStyle(.secondary).clipShape(.rect(cornerRadius: 12))
            Button("Ask") { asking = true }.controlSize(.large)
        }
        .onChange(of: settings.name) { old, new in if old != new { sortOrder = new } }
        .toolbar { ToolbarItem { Button("Add", systemImage: "plus") {} } }
        .alert("Title", isPresented: $asking) { Button("OK") {} } message: { Text("Message") }
    }
}

@available(iOS 18, *)
struct Tabs: View {
    var body: some View { TabView { Tab("Notes", systemImage: "note.text") { SnippetsView() } } }
}
