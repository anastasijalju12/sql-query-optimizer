class Index:
    def __init__(self, index_dict):
        self.attributes = index_dict["attributes"]
        self.type = index_dict["type"]
        self.clustering = index_dict["clustering"]
        self.tree_height = index_dict.get("tree_height")
        self.is_composite = len(self.attributes) > 1

    def contains_attribute(self, attribute):
        if attribute in self.attributes:
            return True
        return False

    def __repr__(self):
        return f"Index(attrs={self.attributes}, type={self.type}, clustering={self.clustering})"

class Attribute:
    def __init__(self, attr_dict):
        self.name = attr_dict["name"]
        self.type = attr_dict["type"]
        self.is_unique = attr_dict["is_unique"]
        self.distinct_values = attr_dict["distinct_values"]

    def __repr__(self):
        return f"Attribute({self.name}, type={self.type}, V={self.distinct_values})"


class Table: #DODATI PODRSKU ZA KOMPOZITNI INDEX?
    def __init__(self, table_dict):
        self.name = table_dict["name"]
        self.num_rows = table_dict["num_rows"]
        self.num_blocks = table_dict["num_blocks"]
        self.rows_per_block = table_dict["rows_per_block"]

        self.attributes = {
            a["name"]: Attribute(a) for a in table_dict["attributes"]
        }
        self.indexes = [Index(i) for i in table_dict["indexes"]]

    def contains_attribute(self, attribute_name):
        return attribute_name in self.attributes

    def get_index_on(self, attribute_name):
        for idx in self.indexes:
            if idx.attributes[0] == attribute_name:
                return idx
        return None

    def get_attribute(self, attribute_name):
        if attribute_name not in self.attributes:
            raise ValueError("Attribute does not exist in table.")
        return self.attributes[attribute_name]

    def __repr__(self):
        return f"Table({self.name}, rows={self.num_rows}, blocks={self.num_blocks})"

class Schema:
    def __init__(self, schema_dict):
        self.tables = {
            tab["name"]: Table(tab) for tab in schema_dict["tables"]
        }

    def get_table(self, table_name):
        if table_name not in self.tables:
            raise ValueError(f"Table '{table_name}' does not exist in schema.")
        return self.tables[table_name]

    def contains_table(self, table_name):
        return table_name in self.tables
    def __repr__(self):
        table_names = []
        for key, value in self.tables.items():
            table_names.append(key)

        return f"Schema - tables = {table_names}"
