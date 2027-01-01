import SwiftUI

struct ContentView: View {
    var body: some View {
        NavigationStack {
            List {
                NavigationLink("Notes") { NotesView() }
                NavigationLink("Tides") { TideListView() }
                NavigationLink("Snippets") { SnippetsView() }
            }
        }
    }
}
