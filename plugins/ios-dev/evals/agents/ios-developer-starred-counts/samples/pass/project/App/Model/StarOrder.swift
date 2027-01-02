/// Starred items first. Each group keeps the order it came in.
func starredFirst<Item>(_ items: [Item], isStarred: (Item) -> Bool) -> [Item] {
    items.filter(isStarred) + items.filter { !isStarred($0) }
}
