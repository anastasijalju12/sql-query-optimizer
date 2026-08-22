import re

QUERY_PATTERN = re.compile(
    r"(?i)SELECT\s+(?P<select>.+?)\s+FROM\s+(?P<from>.+?)"
    r"(?:\s+WHERE\s+(?P<where>.+?))?"
    r"(?:\s+ORDER\s+BY\s+(?P<order>.+))?\s*;?\s*$",
    re.DOTALL
)

# template for one table in from part
TABLE_PATTERN = re.compile(r"(?P<name>\w+)(?:\s+(?P<alias>\w+))?")

# template for reference for attribute "P.Name" or "Name"
ATTR_PATTERN = re.compile(r"(?:(?P<alias>\w+)\.)?(?P<attribute>\w+)")

# template for where part of query
CONDITION_PATTERN = re.compile(
    r"(?P<left>[\w.]+)\s*(?P<operator><=|>=|<>|!=|=|<|>)\s*(?P<right>'[^']*'|\"[^\"]*\"|[\w.]+)"
)

# checking if something is string
STRING_LITERAL_PATTERN = re.compile(r"^'(?P<value>[^']*)'$|^\"(?P<value2>[^\"]*)\"$")

# checking if something is integer or float
NUMBER_PATTERN = re.compile(r"^[+-]?\d+(?:\.\d+)?$")


def parse_sql_query(sql_query):
    sql_query_cleaned = sql_query.strip()

    sql_query_match = QUERY_PATTERN.match(sql_query_cleaned)

    if not sql_query_match:
        raise ValueError(f"The query is not valid.")

    select_line = sql_query_match.group("select")  # "P.Ime"
    from_line = sql_query_match.group("from")      # "Profesor P, Predaje T"
    where_line = sql_query_match.group("where")    # "P.SifP = T.SifPro AND P.SifD = 'RTI' AND T.Semestar = 'L1994'"
    order_line = sql_query_match.group("order")    # None (if ORDER BY doesn't exist)

    tables = parse_from_part(from_line)
    alias_map = build_alias_map(tables)
    select_list = parse_select_part(select_line, alias_map)
    where_list = parse_where_part(where_line, alias_map)
    order_by = None
    if order_line:
        order_by = parse_order_by(order_line, alias_map)

    return {
        "select": select_list,
        "tables": tables,
        "where": where_list,
        "order_by": order_by
    }


def parse_from_part(from_part):
    tables = []

    for table_part in from_part.split(","):
        table_part = table_part.strip()

        parsed_table_part = TABLE_PATTERN.match(table_part)

        if not parsed_table_part:
            raise ValueError(f"The table part of FROM clause is not valid")

        table_name = parsed_table_part.group("name")
        # if alias is not given, alias defaults to the table name itself
        table_alias = parsed_table_part.group("alias") or table_name
        tables.append({"name": table_name, "alias": table_alias})
    return tables


def build_alias_map(tables):
    return {t["alias"]: t["name"] for t in tables}


def parse_select_part(line, alias_map):
    """
    For select_part = "P.Ime, T.Semestar" the output would be:
        [{"alias": "P", "attribute": "Ime"}, {"alias": "T", "attribute": "Semestar"}]
    """
    if not line:
        return []
    parts = line.split(",")
    select_list = []
    for p in parts:
        p = p.strip()
        select_part_match = ATTR_PATTERN.match(p)
        if not select_part_match:
            raise ValueError("Invalid select part.")
        alias = select_part_match.group("alias")
        # only check against alias_map if an alias was actually given
        if alias and alias not in alias_map:
            raise ValueError("Alias is not defined in from clause.")
        attribute = select_part_match.group("attribute")
        select_list.append({"alias": alias, "attribute": attribute})

    return select_list


def parse_where_part(line, alias_map):
    if not line:
        return []

    conditions = []

    parts = re.split(r"(?i)\s+AND\s+", line)

    for p in parts:
        p = p.strip()
        where_part_search = CONDITION_PATTERN.search(p)
        if not where_part_search:
            raise ValueError("Condition in where part of query is not valid.")

        left_part = where_part_search.group("left")
        left_dict = parse_attribute(left_part, alias_map)

        operator = where_part_search.group("operator")

        right_part = where_part_search.group("right")
        right_dict = parse_right_side(right_part, alias_map)

        condition_type = "join" if "attribute" in right_dict else "filter"

        conditions.append({
            "left": left_dict,
            "operator": operator,
            "right": right_dict,
            "type": condition_type
        })
    return conditions


def parse_attribute(attribute_part, alias_map):

    attribute_part = attribute_part.strip()
    match = ATTR_PATTERN.match(attribute_part)
    if not match:
        raise ValueError(f"Cannot parse attribute reference: '{attribute_part}'")

    alias = match.group("alias")          # e.g. "P" or None
    attribute = match.group("attribute")  # e.g. "Ime"

    if alias is None and len(alias_map) == 1:
        alias = next(iter(alias_map.keys()))

    if alias is not None and alias not in alias_map:
        raise ValueError(f"Alias '{alias}' is not defined in FROM clause.")

    return {"alias": alias, "attribute": attribute}


def parse_right_side(right_part, alias_map):

    right_part = right_part.strip()

    match = STRING_LITERAL_PATTERN.match(right_part)
    if match:
        value = match.group("value") if match.group("value") is not None else match.group("value2")
        return {"literal": value}

    if NUMBER_PATTERN.match(right_part):
        if "." in right_part:
            return {"literal": float(right_part)}
        return {"literal": int(right_part)}

    match = ATTR_PATTERN.match(right_part)
    if match:
        alias = match.group("alias")
        attribute = match.group("attribute")

        if alias is None and len(alias_map) == 1:
            alias = next(iter(alias_map.keys()))

        if alias is not None and alias in alias_map:
            return {"alias": alias, "attribute": attribute}

    return {"literal": right_part}


def parse_order_by(order_part, alias_map):
    # ORDER BY has at most one attribute, so we reuse parse_attribute directly
    # instead of parse_select_part (which always returns a list).
    return parse_attribute(order_part.strip(), alias_map)