# Estimates the number of rows remaining after applying selection conditions
# on a single relation. It first estimates the result size of each individual
# filter predicate and then combines multiple predicates connected by AND
# using a selectivity-based cardinality estimation formula.
def selection_size(condition, schema, table_alias_map):
    left = condition["left"]
    table_name = table_alias_map[left["alias"]]
    table = schema.get_table(table_name)
    attribute = table.get_attribute(left["attribute"])

    operator = condition["operator"]

    if operator == "=":
        if attribute.is_unique:
            return 1
        return table.num_rows / attribute.distinct_values

    elif operator == "!=":
        if attribute.is_unique:
            return table.num_rows - 1
        return table.num_rows - table.num_rows / attribute.distinct_values

    elif operator in ("<", "<=", ">", ">="):
        return table.num_rows / 2

    return table.num_rows / 2


def conjunction_size(conditions, schema, table_alias_map, table_name): #size estimation over a single relation r
    table = schema.get_table(table_name)
    nr = table.num_rows
    if not conditions:
        return nr

    s_product=1
    for cond in conditions:
        s_product *= selection_size(cond, schema, table_alias_map)
    nr_powered=pow(nr,len(conditions))
    conjunction=nr * (s_product / nr_powered)
    return conjunction


def composite_conjunction_size(conditions, schema, table_alias_map, table_name, index):
    table = schema.get_table(table_name)
    nr = table.num_rows

    conditions_by_attribute = {}
    for cond in conditions:
        attr_name = cond["left"]["attribute"]
        conditions_by_attribute[attr_name] = cond

    selectivity_product = 1
    for attr_name in index.attributes:
        if attr_name not in conditions_by_attribute:
            return None
        cond = conditions_by_attribute[attr_name]
        size_for_attr = selection_size(cond, schema, table_alias_map)
        selectivity_product *= (size_for_attr / nr)

    return nr * selectivity_product