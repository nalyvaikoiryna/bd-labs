from dataclasses import dataclass, field
from typing import List, Optional, Union, Tuple
from hash import encode_name
MAX_CHILDREN = 4
MAX_KEYS = MAX_CHILDREN - 1   # max separator keys in one node
MIN_CHILDREN = 2              # used for full delete/rebalance (not implemented here)
MIN_KEYS = MIN_CHILDREN - 1

@dataclass
class Leaf:
    keys: List[int] = field(default_factory=list)      # sorted index keys
    vals: List[int] = field(default_factory=list)      # pointers to DB rows (Postgres ids)
    next: Optional["Leaf"] = None                      # leaf chain for fast range scans

@dataclass
class Internal:
    keys: List[int] = field(default_factory=list)      # separator keys (navigation only)
    children: List[Union["Internal", Leaf]] = field(default_factory=list)

Node = Union[Internal, Leaf]

class BPlusTree:
    def __init__(self):
        self.root: Node = Leaf()                        # start as a single empty leaf

    def _find_leaf(self, key: int) -> Leaf:
        node = self.root
        while isinstance(node, Internal):
            i = 0
            # choose first child where key < separator; "=" goes to the right side
            while i < len(node.keys) and key >= node.keys[i]:
                i += 1
            node = node.children[i]
        return node

    def search(self, key: int) -> Optional[int]:
        leaf = self._find_leaf(key)
        # linear scan inside the leaf (leaf size is small: <= MAX_KEYS)
        for k, v in zip(leaf.keys, leaf.vals):
            if k == key:
                return v
        return None

    def range_greater_equal(self, key: int) -> List[int]:
        leaf = self._find_leaf(key)
        out = []
        cur = leaf
        # after the start leaf, we can continue via next pointers (sorted order)
        while cur:
            for k, v in zip(cur.keys, cur.vals):
                if k >= key:
                    out.append(v)
            cur = cur.next
        return out

    def insert(self, key: int, value_id: int):
        leaf = self._find_leaf(key)

        # insert into sorted position
        i = 0
        while i < len(leaf.keys) and leaf.keys[i] < key:
            i += 1
        leaf.keys.insert(i, key)
        leaf.vals.insert(i, value_id)

        # overflow => split leaf
        if len(leaf.keys) > MAX_KEYS:
            self._split_leaf(leaf)

    def _split_leaf(self, leaf: Leaf):
        mid = (len(leaf.keys) + 1) // 2               # split position
        new_leaf = Leaf(
            keys=leaf.keys[mid:],
            vals=leaf.vals[mid:],
            next=leaf.next
        )
        leaf.keys = leaf.keys[:mid]
        leaf.vals = leaf.vals[:mid]
        leaf.next = new_leaf                           # keep leaf chain

        promote_key = new_leaf.keys[0]                 # separator = min key in right leaf
        self._insert_into_parent(leaf, promote_key, new_leaf)

    def _insert_into_parent(self, left: Node, key: int, right: Node):
        # if we split the root, create a new root
        if self.root is left:
            self.root = Internal(keys=[key], children=[left, right])
            return

        parent, idx = self._find_parent(self.root, left)
        # insert separator between left and right children
        parent.keys.insert(idx, key)
        parent.children.insert(idx + 1, right)

        if len(parent.keys) > MAX_KEYS:
            self._split_internal(parent)

    def _split_internal(self, node: Internal):
        mid = len(node.keys) // 2
        promote = node.keys[mid]                       # middle separator goes up

        left_keys = node.keys[:mid]
        right_keys = node.keys[mid+1:]
        left_children = node.children[:mid+1]
        right_children = node.children[mid+1:]

        right = Internal(keys=right_keys, children=right_children)
        # reuse current node as the left part (in-place)
        node.keys = left_keys
        node.children = left_children

        self._insert_into_parent(node, promote, right)

    def _find_parent(self, current: Node, child: Node) -> Tuple[Internal, int]:
        # recursive search from root to find (parent, index_of_child)
        if isinstance(current, Leaf):
            raise ValueError("Parent not found")

        for i, c in enumerate(current.children):
            if c is child:
                return current, i
            if isinstance(c, Internal):
                try:
                    return self._find_parent(c, child)
                except ValueError:
                    pass
        raise ValueError("Parent not found")
    def _leftmost_leaf(self) -> Leaf:
        node = self.root
        while isinstance(node, Internal):
            node = node.children[0]
        return node

    def range_less_equal(self, key: int) -> List[int]:
        out = []
        cur = self._leftmost_leaf()
        while cur:
            for k, v in zip(cur.keys, cur.vals):
                if k <= key:
                    out.append(v)
                else:
                    return out  # далі все буде тільки більше, можна зупинятися
            cur = cur.next
        return out
def rebuild_tree(conn) -> BPlusTree:
    t = BPlusTree()
    with conn.cursor() as cur:
        cur.execute("SELECT id, full_name FROM people")
        for pid, full_name in cur.fetchall():
            t.insert(encode_name(full_name), pid)
    return t