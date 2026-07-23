import json

p = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\DATA\electric_circuits_graph.json"
with open(p, "r", encoding="utf-8") as f:
    data = json.load(f)
    ec = data['Science']['Electric Circuits']
    print("Electric Circuits is of type:", type(ec))
    if isinstance(ec, list):
        print("Length:", len(ec))
        print("First 3 elements:")
        for idx, item in enumerate(ec[:3]):
            print(f" {idx}:", type(item))
            if isinstance(item, dict):
                print("   keys:", list(item.keys()))
                print("   id:", item.get('id'), "label:", item.get('label'))
            else:
                print("   value:", item)
    elif isinstance(ec, dict):
        print("Keys:", list(ec.keys()))

p2 = r"c:\Users\abish\OneDrive\Desktop\Offline_Ai\DATA\dynamic_graph.json"
with open(p2, "r", encoding="utf-8") as f:
    data2 = json.load(f)
    ds = data2['Dynamic_Subject']
    print("\nDynamic_Subject is of type:", type(ds))
    if isinstance(ds, dict):
        print("Keys:", list(ds.keys()))
        first_key = list(ds.keys())[0]
        val = ds[first_key]
        print(f"Value of '{first_key}' is of type:", type(val))
        if isinstance(val, list):
            print("  Length:", len(val))
            print("  First 3 elements:")
            for idx, item in enumerate(val[:3]):
                print(f"   {idx}:", type(item))
                if isinstance(item, dict):
                    print("     keys:", list(item.keys()))
                    print("     id:", item.get('id'), "label:", item.get('label'))
                else:
                    print("     value:", item)
