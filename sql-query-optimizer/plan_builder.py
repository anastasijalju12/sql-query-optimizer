from itertools import combinations


class BestPlan:
    def __init__(self):
        self.cost = float("inf")
        self.plan = None


def all_non_empty_subsets(table_aliases):
    n = len(table_aliases)
    subsets = []
    for size in range(1, n + 1):
        for combo in combinations(table_aliases, size):
            subsets.append(frozenset(combo))
    return subsets


def find_best_plan(table_aliases, base_plan_for, join_step_cost):
    bestplan = {}
    for S in all_non_empty_subsets(table_aliases):
        bestplan[S] = BestPlan()

    def findbestplan(S):

        if bestplan[S].cost != float("inf"):
            return bestplan[S]

        if len(S) == 1:
            alias = next(iter(S))
            plan = base_plan_for(alias)
            bestplan[S].plan = plan
            bestplan[S].cost = plan["cost"]
            return bestplan[S]

        table_list = list(S)
        for size in range(1, len(table_list)):
            for S1_tuple in combinations(table_list, size):
                S1 = frozenset(S1_tuple)

                if len(S - S1) == 0:
                    continue

                P1 = findbestplan(S1)
                P2 = findbestplan(S - S1)

                step = join_step_cost(P1.plan, P2.plan)
                cost = P1.cost + P2.cost + step["cost"]

                if cost < bestplan[S].cost:
                    bestplan[S].cost = cost
                    bestplan[S].plan = {
                        "tables": P1.plan["tables"] + P2.plan["tables"],
                        "cost": cost,
                        "steps": P1.plan["steps"] + P2.plan["steps"] + [step],
                        "num_rows": step["num_rows"],
                        "num_blocks": step["num_blocks"],
                        "rows_per_block": step["rows_per_block"],
                        "single_table": None
                    }

        return bestplan[S]

    full_set = frozenset(table_aliases)
    return findbestplan(full_set)


def find_best_plan_left_deep_join_tree(table_aliases, base_plan_for, join_step_cost):
    bestplan = {}
    for S in all_non_empty_subsets(table_aliases):
        bestplan[S] = BestPlan()

    def findbestplan(S):
        if bestplan[S].cost != float("inf"):
            return bestplan[S]

        if len(S) == 1:
            alias = next(iter(S))
            plan = base_plan_for(alias)
            bestplan[S].plan = plan
            bestplan[S].cost = plan["cost"]
            return bestplan[S]

        for r in S:
            S1 = S - frozenset([r])

            P1 = findbestplan(S1)
            P2 = findbestplan(frozenset([r]))

            step = join_step_cost(P1.plan, P2.plan)
            cost = P1.cost + P2.cost + step["cost"]

            if cost < bestplan[S].cost:
                bestplan[S].cost = cost
                bestplan[S].plan = {
                    "tables": P1.plan["tables"] + P2.plan["tables"],
                    "cost": cost,
                    "steps": P1.plan["steps"] + P2.plan["steps"] + [step],
                    "num_rows": step["num_rows"],
                    "num_blocks": step["num_blocks"],
                    "rows_per_block": step["rows_per_block"],
                    "single_table": None
                }

        return bestplan[S]

    full_set = frozenset(table_aliases)
    return findbestplan(full_set)