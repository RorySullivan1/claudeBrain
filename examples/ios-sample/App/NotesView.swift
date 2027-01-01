import SwiftData
import SwiftUI

struct NotesView: View {
    @Environment(\.modelContext) private var context
    @Query(sort: \Note.createdAt, order: .reverse) private var notes: [Note]
    @State private var adding = false
    @State private var deleteFailed = false
    var body: some View {
        List {
            ForEach(notes) { note in
                NavigationLink(note.text, value: note)
            }
.onDelete { offsets in
    for index in offsets { context.delete(notes[index]) }
    do { try context.save() } catch { context.rollback(); deleteFailed = true }
}
        }
.overlay {
    if _notes.fetchError != nil {
        ContentUnavailableView(
            "Couldn't load your notes",
            systemImage: "exclamationmark.triangle",
            description: Text("Close the app and open it again.")
        )
    } else if notes.isEmpty {
        ContentUnavailableView("No notes yet", systemImage: "note.text")
    }
}
        .navigationTitle("Notes")
        .navigationDestination(for: Note.self) { note in Text(note.text) }
        .toolbar { Button("Add note", systemImage: "plus") { adding = true } }
        .sheet(isPresented: $adding) { NoteForm() }
        .alert("Not deleted", isPresented: $deleteFailed) {}
    }
}
