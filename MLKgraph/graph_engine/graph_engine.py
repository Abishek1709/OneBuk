import json
from MLKgraph.utils.concept_normalizer import get_embedding


class MultiLayerGraph:

    def __init__(self):

        self.concepts = {}
        self.dependencies = {}
        self.formulas = {}
        self.misconceptions = {}
        self.experiments = {}
        self.metadata = {}

        # 🔥 NEW: Embedding system
        self.concept_list = []
        self.concept_vectors = []

    def load_all(self):
        try:
            if os.path.exists("DATA/dynamic_graph.json"):
                self.concepts = json.load(open("DATA/dynamic_graph.json", encoding="utf-8"))
            elif os.path.exists("DATA/electric_circuits_graph.json"):
                self.concepts = json.load(open("DATA/electric_circuits_graph.json", encoding="utf-8"))
        except Exception as e:
            print(f"⚠️ Graph load error (concepts): {e}")

        # Other layers
        for layer, path in [
            ("dependencies", "MLKgraph/graphs/science_dependency_graph.json"),
            ("formulas", "MLKgraph/graphs/science_formula_graph.json"),
            ("misconceptions", "MLKgraph/graphs/science_misconception_graph.json"),
            ("experiments", "MLKgraph/graphs/science_experiment_graph.json"),
            ("metadata", "MLKgraph/graphs/science_metadata_graph.json")
        ]:
            if os.path.exists(path):
                try:
                    setattr(self, layer, json.load(open(path, encoding="utf-8")))
                except Exception as e:
                    print(f"⚠️ Graph load error ({layer}): {e}")

        # 🔥 VERY IMPORTANT
        self.build_concept_embeddings()

    def inject_dynamic_data(self, graph_data):
        """
        Manually injects dynamically generated graph structures.
        graph_data: {concepts: {}, dependencies: {}, formulas: {}, misconceptions: {}}
        """
        if "concepts" in graph_data:
            self.concepts = graph_data["concepts"]
        if "dependencies" in graph_data:
            self.dependencies.update(graph_data["dependencies"])
        if "formulas" in graph_data:
            self.formulas.update(graph_data["formulas"])
        if "misconceptions" in graph_data:
            self.misconceptions.update(graph_data["misconceptions"])
        
        # Rebuild embeddings to recognize new concepts
        self.build_concept_embeddings()
        print(f"⚡ Graph Engine: Injected {len(self.concepts)} dynamic subjects.")

    # -----------------------------
    # BUILD EMBEDDINGS (NEW)
    # -----------------------------
    def build_concept_embeddings(self):

        self.concept_list = []
        self.concept_vectors = []

        for subject in self.concepts:
            for chapter in self.concepts[subject]:
                for node in self.concepts[subject][chapter]:

                    name = node["name"]

                    self.concept_list.append(name)
                    self.concept_vectors.append(get_embedding(name))

    # -----------------------------
    # GET CONCEPT DATA
    # -----------------------------
    def get_concept(self, concept_name):

        for subject in self.concepts:
            for chapter in self.concepts[subject]:
                for node in self.concepts[subject][chapter]:

                    if node["name"].lower() == concept_name.lower():
                        return node

        return None

    # -----------------------------
    # GET MISCONCEPTIONS
    # -----------------------------
    def get_misconceptions(self, concept_name):
        concept = self.get_concept(concept_name)
        if concept:
            return concept.get("misconceptions", [])
        return self.misconceptions.get(concept_name, [])

    # -----------------------------
    # GET FORMULA
    # -----------------------------
    def get_formula(self, concept_name):
        concept = self.get_concept(concept_name)
        if concept:
            return concept.get("formula", {})
        return self.formulas.get(concept_name, {})

    # -----------------------------
    # GET DEPENDENCIES
    # -----------------------------
    def get_dependencies(self, concept_name):
        concept = self.get_concept(concept_name)
        if concept:
            return concept.get("dependencies", [])
        return self.dependencies.get(concept_name, [])

    # -----------------------------
    # GET NEXT CONCEPT
    # -----------------------------
    def get_next_concept(self, concept_name):

        for key, value in self.dependencies.items():
            if concept_name in value:
                return key

        return None

    # -----------------------------
    # GET EXPERIMENT
    # -----------------------------
    def get_experiment(self, concept_name):
        concept = self.get_concept(concept_name)
        if concept:
            return concept.get("experimental_link", None)
        return self.experiments.get(concept_name, None)