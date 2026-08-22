import math
from constants import HASH_INDEX_ACCESS_COST
from single_relation_estimation import selection_size

# A1 - linear search, equality on key attribute
# Full formula with tT/tS: (br/2)*tT + 1*tS
# This formula (block transfers only, seek component excluded): br/2
def linear_search_key_cost(table): #doesn't use index, instead scan whole table
    br = table.num_blocks
    return br / 2

# A1 - linear search, equality on non-key attribute (or general case)
# Full formula with tT/tS: br*tT + 1*tS
# This formula (block transfers only, seek component excluded): br
def linear_search_nonkey_cost(table):#doesn't use index, instead scan whole table
    br = table.num_blocks
    return br

# A2 - clustering B+ index, equality on key attribute
# Assumption: internal nodes are NOT in memory (using full tree height), otherwise return 1 for this formula
# Full formula with tT/tS: (hi + 1)*(tT + tS)
# This formula (block transfers only): hi + 1
def clustering_index_key_cost(index): # btree index
    return index.tree_height + 1

# A3 - clustering B+ index, equality on non-key attribute
# b = number of blocks containing records that satisfy the condition (selection result)
# Full formula with tT/tS: hi*(tT + tS) + tS + tT*b
# This formula (block transfers only): hi + b
def clustering_index_nonkey_cost(index, rows_num, table): # btree index
    b = math.ceil(rows_num / table.rows_per_block)
    return index.tree_height + b

# A4 - secondary B+ index, equality on key attribute (candidate key)
# Full formula with tT/tS: (hi + 1)*(tT + tS)
# This formula (block transfers only): hi + 1
def secondary_index_key_cost(index): # btree index
    return index.tree_height + 1

# A4 - secondary B+ index, equality on non-key attribute
# n = number of records that satisfy the condition (may be in different blocks, IO per record)
# Full formula with tT/tS: (hi + n)*(tT + tS)
# This formula (block transfers only): hi + n
def secondary_index_nonkey_cost(index, rows_num): # btree index
    return index.tree_height + rows_num

"""
A hash function tells you exactly which bucket to look in, for a given ID value. So, when you look for ID=17:
You calculate hash(17) → you get e.g. "bucket_1"
You know exactly where on the disk that bucket is physically located (no lookups!)
You go directly there
Now — what exactly does "two disk accesses" mean
Access 1 — "index access":
The disk has to read that specific bucket (a small block on the disk where the hash index for that value lives). This returns you a pointer (address) — not the data itself, but just "where the exact row is in the main table". This is one block transfer (you load a small part of the hash index into the buffer).
Access 2 — "data access":
Now, once you have the pointer from step 1, you go to that exact address in the main table (Professor) and read that specific block where the row with ID=17 physically lives. This is a second, separate block transfer (you load a block from the table itself into the buffer)."""

# Hash index, equality on key attribute (candidate key)
# Exactly one record is fetched - one access to the hash table
# Full formula with tT/tS: (1 index access + 1 data access)*(tT + tS), approximated here with a constant
# This formula (block transfers only): HASH_INDEX_ACCESS_COST (constant 1.2, "fudge factor" - query optimization, slide 34)
def hash_index_key_cost(rows_num): # hash index
    return HASH_INDEX_ACCESS_COST

# Hash index, equality on non-key attribute
# rows_num = number of records that satisfy the condition (n records fetched after accessing the bucket)
# Full formula with tT/tS: (1 + n)*(tT + tS)
# This formula (block transfers only): HASH_INDEX_ACCESS_COST * rows_num
def hash_index_nonkey_cost(rows_num): # hash index
    return HASH_INDEX_ACCESS_COST * rows_num

def composite_index_key_cost(index):
    if index.type == "hash":
        return hash_index_key_cost(rows_num=1)
    return secondary_index_key_cost(index)


def composite_index_nonkey_cost(index, rows_num):
    if index.type == "hash":
        return hash_index_nonkey_cost(rows_num)
    return secondary_index_nonkey_cost(index, rows_num)

def best_selection_algorithm(condition, schema, table_alias_map):
    left = condition["left"]
    table_name = table_alias_map[left["alias"]]
    table = schema.get_table(table_name)
    attribute = table.get_attribute(left["attribute"])
    operator = condition["operator"]
    attr_unique = attribute.is_unique
    rows_num = selection_size(condition, schema, table_alias_map)
    index = table.get_index_on(left["attribute"])

    candidates = []

    is_key = operator == "=" and attr_unique
    if is_key:
        candidates.append(("linear_search", linear_search_key_cost(table)))
    else:
        candidates.append(("linear_search", linear_search_nonkey_cost(table)))

    if index is not None:
        if operator == "=":
            if index.type == "hash":
                if attr_unique:
                    candidates.append(("hash_index_key_cost", hash_index_key_cost(rows_num)))
                else:
                    candidates.append(("hash_index_nonkey_cost", hash_index_nonkey_cost(rows_num)))

            elif index.type == "btree":
                if index.clustering:
                    if attr_unique:
                        candidates.append(("clustering_btree_key", clustering_index_key_cost(index)))
                    else:
                        candidates.append(("clustering_btree_nonkey", clustering_index_nonkey_cost(index, rows_num, table)))
                else:
                    if attr_unique:
                        candidates.append(("secondary_btree_key", secondary_index_key_cost(index)))
                    else:
                        candidates.append(("secondary_btree_nonkey", secondary_index_nonkey_cost(index, rows_num)))

        else:
            if index.type == "btree":
                if index.clustering:
                    candidates.append(("clustering_btree_range", clustering_index_nonkey_cost(index, rows_num, table)))
                else:
                    candidates.append(("secondary_btree_range", secondary_index_nonkey_cost(index, rows_num)))

    best = min(candidates, key=lambda c: c[1])
    return {
        "algorithm": best[0],
        "cost": best[1],
        "estimated_size": rows_num
    }

