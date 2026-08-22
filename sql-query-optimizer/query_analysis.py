def group_filters_by_table(where_conditions):
    filters_by_table = {}

    for cond in where_conditions:
        if cond["type"] != "filter":
            continue

        alias = cond["left"]["alias"]
        if alias not in filters_by_table:
            filters_by_table[alias] = []
        filters_by_table[alias].append(cond)

    return filters_by_table


def group_joins_by_table_pair(where_conditions):
    joins_by_pair = {}

    for cond in where_conditions:
        if cond["type"] != "join":
            continue

        left_alias = cond["left"]["alias"]
        right_alias = cond["right"]["alias"]

        pair_key = frozenset([left_alias, right_alias])

        if pair_key not in joins_by_pair:
            joins_by_pair[pair_key] = []
        joins_by_pair[pair_key].append(cond)

    return joins_by_pair