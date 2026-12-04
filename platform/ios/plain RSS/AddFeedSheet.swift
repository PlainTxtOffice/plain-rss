import SwiftUI

struct AddFeedSheet: View {
    /// Returns an error message to show, or nil on success.
    let onAdd: (String) async -> String?

    @Environment(\.dismiss) private var dismiss
    @State private var urlText = ""
    @State private var isAdding = false
    @State private var addTask: Task<Void, Never>?
    @State private var errorMessage: String?
    @FocusState private var isFieldFocused: Bool

    private var trimmedURL: String {
        urlText.trimmingCharacters(in: .whitespacesAndNewlines)
    }

    var body: some View {
        NavigationStack {
            Form {
                Section {
                    TextField("example.com/feed.xml", text: $urlText)
                        .textInputAutocapitalization(.never)
                        .keyboardType(.URL)
                        .textContentType(.URL)
                        .autocorrectionDisabled()
                        .submitLabel(.done)
                        .focused($isFieldFocused)
                        .disabled(isAdding)
                        .onSubmit(add)
                } header: {
                    Text("Feed URL")
                } footer: {
                    if let errorMessage {
                        Text(errorMessage)
                            .foregroundStyle(.red)
                    } else {
                        Text("Enter the address of an RSS or Atom feed, a website, or a YouTube channel.")
                    }
                }
            }
            .navigationTitle("Add Feed")
            .navigationBarTitleDisplayMode(.inline)
            .toolbar {
                ToolbarItem(placement: .cancellationAction) {
                    Button("Cancel") {
                        addTask?.cancel()
                        dismiss()
                    }
                }
                ToolbarItem(placement: .confirmationAction) {
                    if isAdding {
                        ProgressView()
                    } else {
                        Button("Add", action: add)
                            .disabled(trimmedURL.isEmpty)
                    }
                }
            }
        }
        .presentationDetents([.medium])
        .interactiveDismissDisabled(isAdding)
        .onAppear { isFieldFocused = true }
    }

    private func add() {
        guard !trimmedURL.isEmpty, !isAdding else { return }
        isAdding = true
        errorMessage = nil

        addTask = Task {
            let error = await onAdd(trimmedURL)
            guard !Task.isCancelled else { return }
            if let error {
                errorMessage = error
                isAdding = false
            } else {
                dismiss()
            }
        }
    }
}
