import Foundation

struct Tide: Decodable, Identifiable, Sendable {
    let id: Int
    let place: String
    let metres: Double
}

struct TideClient: Sendable {
    var send: @Sendable (URLRequest) async throws -> (Data, URLResponse) = {
        try await URLSession.shared.data(for: $0)
    }

    func tides() async throws -> [Tide] {
        guard let url = URL(string: "https://example.com/tides.json") else {
            throw URLError(.badURL)
        }
        let (data, response) = try await send(URLRequest(url: url, timeoutInterval: 15))
        guard let http = response as? HTTPURLResponse, (200...299).contains(http.statusCode) else {
            throw URLError(.badServerResponse)
        }
        return try JSONDecoder().decode([Tide].self, from: data)
    }
}
