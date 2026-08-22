import os

from utils import load_json
from parser import parse_sql_query
from schema import Schema
from single_relation_estimation import selection_size
from query_analysis import group_filters_by_table, group_joins_by_table_pair
from plan_execution import make_filtered_one_table_stats, make_join_step_cost, apply_order_by, apply_projection, is_table_sorted_on_attribute
from plan_builder import find_best_plan_left_deep_join_tree


def build_alias_map(tables):
    return {table["alias"]: table["name"] for table in tables}


if __name__ == "__main__":
    path = "test_data/schema.json"
    data = load_json(path)
    schema = Schema(data)
    buffer_size = load_json("test_data/config.json")["buffer_size"]

    test_files = [
        "simple_10.txt", "simple_09.txt", "simple_08.txt", "simple_07.txt",
        "simple_06.txt", "simple_05.txt", "simple_04.txt", "simple_03.txt",
        "simple_02.txt", "simple_01.txt",
        "query2.txt", "query1.txt",
        "complex_10.txt", "complex_09.txt", "complex_08.txt", "complex_07.txt",
        "complex_06.txt", "complex_05.txt", "complex_04.txt", "complex_03.txt",
        "complex_02.txt", "complex_01.txt"
    ]

    for file_name in test_files:
        file_path = os.path.join("test_data/queries", file_name)

        with open(file_path, "r", encoding="utf-8") as f:
            sql = f.read().strip()

        print("=" * 40)
        print(f"FILE: {file_name}")

        parsed = parse_sql_query(sql)

        print("Parsed query:")
        print("  select:", parsed["select"])
        print("  tables:", parsed["tables"])
        print("  where:", parsed["where"])
        print("  order_by:", parsed["order_by"])

        print()
        print("Schema check:")
        for t in parsed["tables"]:
            table_obj = schema.get_table(t["name"])
            print(f"  {t['alias']} -> {table_obj}")
            print(f"    indexes: {table_obj.indexes}")

        table_alias_map = build_alias_map(parsed["tables"])
        table_aliases = list(table_alias_map.keys())

        print()
        print("Selection size estimation:")
        filter_conditions = [c for c in parsed["where"] if c["type"] == "filter"]
        for cond in filter_conditions:
            size = selection_size(cond, schema, table_alias_map)
            print(f"  {cond['left']['alias']}.{cond['left']['attribute']} {cond['operator']} ... -> estimated size: {size}")

        filters_by_table = group_filters_by_table(parsed["where"])
        print()
        print("Filters grouped by table alias:")
        for alias, conds in filters_by_table.items():
            print(f"  {alias}: {conds}")

        joins_by_pair = group_joins_by_table_pair(parsed["where"])
        print()
        print("Joins grouped by table pair:")
        for pair, conds in joins_by_pair.items():
            print(f"  {set(pair)}: {conds}")

        base_plan_for = make_filtered_one_table_stats(schema, table_alias_map, filters_by_table)
        join_step_cost = make_join_step_cost(schema, table_alias_map, joins_by_pair, buffer_size)

        best = find_best_plan_left_deep_join_tree(table_aliases, base_plan_for, join_step_cost)

        final_plan = apply_order_by(best.plan, parsed["order_by"], schema, table_alias_map, buffer_size)
        final_plan = apply_projection(final_plan, parsed["select"])

        print()
        print("Best plan found:")
        print("Tables order:", final_plan["tables"])
        print("Total cost:", final_plan["cost"])
        print()
        print("Steps:")
        for step in final_plan["steps"]:
            print(f"  {step['operation']}: algorithm={step['algorithm']}, cost={step['cost']}")

        print()