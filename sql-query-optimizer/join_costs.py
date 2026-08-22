import math
from constants import HASH_INDEX_ACCESS_COST
from sort_cost import external_sort_cost

from selection_costs import (
    clustering_index_key_cost,
    clustering_index_nonkey_cost,
    secondary_index_key_cost,
    secondary_index_nonkey_cost,
    hash_index_key_cost,
    hash_index_nonkey_cost
)


def nested_loop_join_cost(outer_table, inner_table, M):  # bs+br if the entire inner relation fits in the buffer, otherwise nr*bs+br
    nr = outer_table.num_rows
    br = outer_table.num_blocks
    bs = inner_table.num_blocks

    if bs <= M:
        return br + bs

    return br + nr * bs


def block_nested_loop_join_cost(outer_table, inner_table, M):  # br + ceil(br/(M-2))*bs
    br = outer_table.num_blocks
    bs = inner_table.num_blocks
    return br + math.ceil(br / (M - 2)) * bs


def indexed_nested_loop_join_cost(outer_table, inner_selection_cost):  # br + nr*c
    br = outer_table.num_blocks
    nr = outer_table.num_rows
    return br + nr * inner_selection_cost


def merge_join_cost(left_table, right_table, left_sorted, right_sorted, M):  # br+bs (+ sorting cost if a relation is not already sorted)
    br = left_table.num_blocks
    bs = right_table.num_blocks

    cost = br + bs

    if not left_sorted:
        cost += external_sort_cost(br, M)
    if not right_sorted:
        cost += external_sort_cost(bs, M)

    return cost


def hash_join_cost(left_table, right_table, M, bb=1):  # 3*(br+bs)+4*nh (without recursion) or 2*(br+bs)*passes+br+bs (with recursion)
    br = left_table.num_blocks
    bs = right_table.num_blocks

    nh = math.ceil(bs / M) * HASH_INDEX_ACCESS_COST

    recursive_partitioning_needed = M <= math.sqrt(bs)

    if not recursive_partitioning_needed:
        return 3 * (br + bs) + 4 * nh

    logarithmic_base = math.floor(M / bb) - 1
    if logarithmic_base <= 1:
        logarithmic_base = 2

    num_passes = math.ceil(math.log(bs / M, logarithmic_base))
    num_passes = max(num_passes, 0)

    return 2 * (br + bs) * num_passes + br + bs


# -------------------------------------BEST ALGORITHM CALCULATION-----------------------------------------------------------

def matching_rows_per_outer_row(inner_table, join_attribute):  # Number of inner relation rows matching one outer relation row (ns/V(A,s))
    attribute = inner_table.get_attribute(join_attribute)
    dis_values = attribute.distinct_values
    if attribute.is_unique:
        dis_values = inner_table.num_rows
    return inner_table.num_rows / dis_values


def inner_selection_cost(table, attribute_name, matching_rows_estimate):  # Cost of a single index lookup in the inner relation during indexed nested-loop join
    attribute = table.get_attribute(attribute_name)
    index = table.get_index_on(attribute_name)

    if index is None:
        return None

    if index.type == "hash":
        if attribute.is_unique:
            return hash_index_key_cost(matching_rows_estimate)
        else:
            return hash_index_nonkey_cost(matching_rows_estimate)
    elif index.type == "btree":
        if index.clustering:
            if attribute.is_unique:
                return clustering_index_key_cost(index)
            else:
                return clustering_index_nonkey_cost(index, matching_rows_estimate, table)
        else:
            if attribute.is_unique:
                return secondary_index_key_cost(index)
    return secondary_index_nonkey_cost(index, matching_rows_estimate)


def best_join_algorithm(left_table, right_table, left_attr, right_attr, left_sorted, right_sorted, M):
    candidates = []

    def try_nested_loop():
        nl_left_outer = nested_loop_join_cost(left_table, right_table, M)
        candidates.append(("nested_loop_join_left_as_outer", nl_left_outer))

        nl_right_outer = nested_loop_join_cost(right_table, left_table, M)
        candidates.append(("nested_loop_join_right_as_outer", nl_right_outer))

    def try_block_nested_loop():
        bnl_left_outer = block_nested_loop_join_cost(left_table, right_table, M)
        candidates.append(("block_nested_loop_join_left_as_outer", bnl_left_outer))

        bnl_right_outer = block_nested_loop_join_cost(right_table, left_table, M)
        candidates.append(("block_nested_loop_join_right_as_outer", bnl_right_outer))

    def try_indexed_nested_loop():
        matching_in_right = matching_rows_per_outer_row(right_table, right_attr)
        right_index_cost = inner_selection_cost(right_table, right_attr, matching_in_right)
        if right_index_cost is not None:
            inl_left_outer = indexed_nested_loop_join_cost(left_table, right_index_cost)
            candidates.append(("indexed_nested_loop_join_left_as_outer", inl_left_outer))

        matching_in_left = matching_rows_per_outer_row(left_table, left_attr)
        left_index_cost = inner_selection_cost(left_table, left_attr, matching_in_left)
        if left_index_cost is not None:
            inl_right_outer = indexed_nested_loop_join_cost(right_table, left_index_cost)
            candidates.append(("indexed_nested_loop_join_right_as_outer", inl_right_outer))

    def try_merge_join():
        mj_cost = merge_join_cost(left_table, right_table, left_sorted, right_sorted, M)
        candidates.append(("merge_join", mj_cost))

    def try_hash_join():
        hj_cost = hash_join_cost(left_table, right_table, M)
        candidates.append(("hash_join", hj_cost))

    try_nested_loop()
    try_block_nested_loop()
    try_indexed_nested_loop()
    try_merge_join()
    try_hash_join()

    best = min(candidates, key=lambda c: c[1])
    return {
        "algorithm": best[0],
        "cost": best[1]
    }