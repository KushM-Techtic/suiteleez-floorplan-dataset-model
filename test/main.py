import json

input_json = "instances_default.json"
output_json = "image_id_1.json"
target_image_id = 1

with open(input_json, "r") as f:
    data = json.load(f)

filtered_images = [img for img in data["images"] if img["id"] == target_image_id]
filtered_annotations = [ann for ann in data["annotations"] if ann["image_id"] == target_image_id]

filtered_data = {
    "licenses": data.get("licenses", []),
    "info": data.get("info", {}),
    "categories": data.get("categories", []),
    "images": filtered_images,
    "annotations": filtered_annotations
}

with open(output_json, "w") as f:
    json.dump(filtered_data, f, indent=2)

print("Saved:", output_json)
print("Annotations:", len(filtered_annotations))