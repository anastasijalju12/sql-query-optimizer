import math

from join_costs import best_join_algorithm,block_nested_loop_join_cost
from selection_costs import best_selection_algorithm, composite_index_key_cost, composite_index_nonkey_cost
from single_relation_estimation import conjunction_size, composite_conjunction_size
from sort_cost import external_sort_cost

class DummyAttribute:
    is_unique = False
    distinct_values = 1


class PlanRelation:
    def __init__(self, num_rows, num_blocks, real_table=None):
        self.num_rows = num_rows
        self.num_blocks = num_blocks
        self.real_table = real_table

    def get_attribute(self, name):
        if self.real_table is not None:
            return self.real_table.get_attribute(name)
        return DummyAttribute()

    def get_index_on(self, name):
        if self.real_table is not None:
            return self.real_table.get_index_on(name)
        return None

    @property
    def rows_per_block(self):
        if self.real_table is not None:
            return self.real_table.rows_per_block
        return 1


def is_table_sorted_on_attribute(table, attribute_name):
    index = table.get_index_on(attribute_name)
    if index is None:
        return False
    if index.clustering:
        return True
    else:
        return False


def find_join_conditions(tables1, tables2, two_tables_joins):
    conditions = []

    for a in tables1:
        for b in tables2:
            pair_key = frozenset([a, b])
            if pair_key in two_tables_joins:
                conditions.extend(two_tables_joins[pair_key])

    return conditions


def make_filtered_one_table_stats(schema, table_alias_map, filters_of_table): # slide 8, query processing

    def filtered_one_table_stats(alias):
        table_name = table_alias_map[alias]
        table = schema.get_table(table_name)
        conditions = filters_of_table.get(alias, [])

        if not conditions:
            return {
                "tables": [alias],
                "cost": table.num_blocks,
                "steps": [{
                    "operation": f"full scan on {alias}",
                    "algorithm": "linear_search",
                    "cost": table.num_blocks
                }],
                "num_rows": table.num_rows,
                "num_blocks": table.num_blocks,
                "rows_per_block": table.rows_per_block,
                "single_table": {"alias": alias, "table": table}
            }

        best_result = None
        best_composite_index = None

        for index in table.indexes:
            if index.is_composite:
                composite_size = composite_conjunction_size(conditions, schema, table_alias_map, table_name, index)
                if composite_size is not None:
                    is_key = composite_size <= 1
                    if is_key:
                        composite_cost = composite_index_key_cost(index)
                    else:
                        composite_cost = composite_index_nonkey_cost(index, composite_size)

                    if best_result is None or composite_cost < best_result["cost"]:
                        best_result = {"algorithm": "composite_index", "cost": composite_cost}
                        best_composite_index = index

        for cond in conditions:
            result = best_selection_algorithm(cond, schema, table_alias_map)
            if best_result is None or result["cost"] < best_result["cost"]:
                best_result = result
                best_composite_index = None

        if best_composite_index is not None:
            rows_num_after_conjunction = composite_conjunction_size(conditions, schema, table_alias_map, table_name,
                                                                    best_composite_index)
        else:
            rows_num_after_conjunction = conjunction_size(conditions, schema, table_alias_map, table_name)

        block_num_after_conjunction = math.ceil(rows_num_after_conjunction / table.rows_per_block)

        step = {
            "operation": f"selection on {alias}",
            "algorithm": best_result["algorithm"],
            "cost": best_result["cost"]
        }

        return {
            "tables": [alias],
            "cost": best_result["cost"],
            "steps": [step],
            "num_rows": rows_num_after_conjunction,
            "num_blocks": block_num_after_conjunction,
            "rows_per_block": table.rows_per_block,
            "single_table": {"alias": alias, "table": table}
        }

    return filtered_one_table_stats

def estimate_join_result_size(nr, ns, v1, v2, attr1_is_unique, attr2_is_unique): # slide 27 query optimization
    if attr1_is_unique:
        return ns

    if attr2_is_unique:
        return nr

    size_using_1 = (nr * ns) / v1
    size_using_2 = (nr * ns) / v2

    return min(size_using_1, size_using_2)

def make_join_step_cost(schema, table_alias_map, two_tables_joins, M):
    def join_step_cost(plan1, plan2):
        conditions = find_join_conditions(plan1["tables"], plan2["tables"], two_tables_joins)
        if not conditions:

            table1_real = plan1["single_table"]["table"] if plan1["single_table"] is not None else None
            table2_real = plan2["single_table"]["table"] if plan2["single_table"] is not None else None

            relation1 = PlanRelation(plan1["num_rows"], plan1["num_blocks"], table1_real)
            relation2 = PlanRelation(plan2["num_rows"], plan2["num_blocks"], table2_real)


            cost_1_outer = block_nested_loop_join_cost(relation1, relation2, M)
            cost_2_outer = block_nested_loop_join_cost(relation2, relation1, M)
            cross_cost = min(cost_1_outer, cost_2_outer)

            cross_rows = plan1["num_rows"] * plan2["num_rows"]
            new_rows_per_block = min(plan1["rows_per_block"], plan2["rows_per_block"])
            cross_blocks = math.ceil(cross_rows / new_rows_per_block)

            return {
                "operation": f"cross join {plan1['tables']} with {plan2['tables']}",
                "algorithm": "block_nested_loop (cartesian)",
                "cost": cross_cost,
                "num_rows": cross_rows,
                "num_blocks": cross_blocks,
                "rows_per_block": new_rows_per_block
            }

        best_result = None
        best_primary_index = None

        for i, candidate_condition in enumerate(conditions):
            cond_left_alias = candidate_condition["left"]["alias"]
            cond_left_attr = candidate_condition["left"]["attribute"]
            cond_right_alias = candidate_condition["right"]["alias"]
            cond_right_attr = candidate_condition["right"]["attribute"]

            if cond_left_alias in plan1["tables"]:
                attr1, attr2 = cond_left_attr, cond_right_attr
                alias1, alias2 = cond_left_alias, cond_right_alias
            else:
                attr1, attr2 = cond_right_attr, cond_left_attr
                alias1, alias2 = cond_right_alias, cond_left_alias

            table1_real = plan1["single_table"]["table"] if plan1["single_table"] is not None else None
            table2_real = plan2["single_table"]["table"] if plan2["single_table"] is not None else None

            relation1 = PlanRelation(plan1["num_rows"], plan1["num_blocks"], table1_real)
            relation2 = PlanRelation(plan2["num_rows"], plan2["num_blocks"], table2_real)

            sorted1 = False
            if plan1["single_table"] is not None:
                sorted1 = is_table_sorted_on_attribute(plan1["single_table"]["table"], attr1)

            sorted2 = False
            if plan2["single_table"] is not None:
                sorted2 = is_table_sorted_on_attribute(plan2["single_table"]["table"], attr2)

            candidate_result = best_join_algorithm(relation1, relation2, attr1, attr2, sorted1, sorted2, M)

            if best_result is None or candidate_result["cost"] < best_result["cost"]:
                best_result = candidate_result
                best_primary_index = i
                best_attr1, best_attr2 = attr1, attr2
                best_alias1, best_alias2 = alias1, alias2

        primary_condition = conditions[best_primary_index]
        result = best_result
        attr1, attr2 = best_attr1, best_attr2
        alias1, alias2 = best_alias1, best_alias2

        table1_name = table_alias_map[alias1]
        table2_name = table_alias_map[alias2]

        attribute1 = schema.get_table(table1_name).get_attribute(attr1)
        attribute2 = schema.get_table(table2_name).get_attribute(attr2)

        v1 = min(attribute1.distinct_values, plan1["num_rows"])
        v2 = min(attribute2.distinct_values, plan2["num_rows"])

        nr = plan1["num_rows"]
        ns = plan2["num_rows"]

        estimated_rows_num = estimate_join_result_size(nr, ns, v1, v2, attribute1.is_unique, attribute2.is_unique)

        extra_conditions = conditions[:best_primary_index] + conditions[best_primary_index + 1:]
        for extra_cond in extra_conditions:
            extra_left_alias = extra_cond["left"]["alias"]
            extra_left_attr = extra_cond["left"]["attribute"]
            extra_right_alias = extra_cond["right"]["alias"]
            extra_right_attr = extra_cond["right"]["attribute"]

            if extra_left_alias in plan1["tables"]:
                e_attr1, e_attr2 = extra_left_attr, extra_right_attr
                e_alias1, e_alias2 = extra_left_alias, extra_right_alias
            else:
                e_attr1, e_attr2 = extra_right_attr, extra_left_attr
                e_alias1, e_alias2 = extra_right_alias, extra_left_alias

            e_table1_name = table_alias_map[e_alias1]
            e_table2_name = table_alias_map[e_alias2]

            e_attribute1 = schema.get_table(e_table1_name).get_attribute(e_attr1)
            e_attribute2 = schema.get_table(e_table2_name).get_attribute(e_attr2)

            e_v1 = min(e_attribute1.distinct_values, plan1["num_rows"])
            e_v2 = min(e_attribute2.distinct_values, plan2["num_rows"])

            extra_selectivity = 1 / max(e_v1, e_v2)
            estimated_rows_num = estimated_rows_num * extra_selectivity

        new_rows_per_block = min(plan1["rows_per_block"], plan2["rows_per_block"])
        new_num_blocks = math.ceil(estimated_rows_num / new_rows_per_block)

        return {
            "operation": f"join {plan1['tables']} with {plan2['tables']}",
            "algorithm": result["algorithm"],
            "cost": result["cost"],
            "num_rows": estimated_rows_num,
            "num_blocks": new_num_blocks,
            "rows_per_block": new_rows_per_block
        }

    return join_step_cost

def apply_order_by(final_plan, order_by, schema, table_alias_map, M):
    if order_by is None:
        return final_plan

    alias = order_by["alias"]
    attribute_name = order_by["attribute"]

    already_sorted = False
    if final_plan["single_table"] is not None:
        already_sorted = is_table_sorted_on_attribute(final_plan["single_table"]["table"], attribute_name)

    if already_sorted:
        return final_plan

    sort_cost = external_sort_cost(final_plan["num_blocks"], M)

    step = {
        "operation": f"order by {alias}.{attribute_name}",
        "algorithm": "external_sort_merge",
        "cost": sort_cost
    }

    return {
        "tables": final_plan["tables"],
        "cost": final_plan["cost"] + sort_cost,
        "steps": final_plan["steps"] + [step],
        "num_rows": final_plan["num_rows"],
        "num_blocks": final_plan["num_blocks"],
        "rows_per_block": final_plan["rows_per_block"],
        "single_table": final_plan["single_table"]
    }

def apply_projection(final_plan, select_list):
    columns = [f"{item['alias']}.{item['attribute']}" if item['alias'] else item['attribute'] for item in select_list]
    columns_str = ", ".join(columns)

    step = {
        "operation": f"projection on ({columns_str})",
        "algorithm": "pipelining",
        "cost": 0
    }

    return {
        "tables": final_plan["tables"],
        "cost": final_plan["cost"] + step["cost"],
        "steps": final_plan["steps"] + [step],
        "num_rows": final_plan["num_rows"],
        "num_blocks": final_plan["num_blocks"],
        "rows_per_block": final_plan["rows_per_block"],
        "single_table": final_plan["single_table"]
    }