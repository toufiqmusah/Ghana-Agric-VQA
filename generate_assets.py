import json, os, random, math
from collections import Counter
from PIL import Image, ImageDraw, ImageFont

COCO_DIR = "dataset/rail_coco"
IMG_DIR = "RAIL-Dataset-Images"
OUT_DIR = "ghana-agricVQA"

random.seed(42)
os.makedirs(f"{OUT_DIR}/detections", exist_ok=True)
os.makedirs(f"{OUT_DIR}/pairs", exist_ok=True)

# ── 1. Detection overlay images ────────────────────────────────
with open(f"{COCO_DIR}/train.json") as f:
    coco = json.load(f)

cat_id_to_name = {c["id"]: c["name"] for c in coco["categories"]}
cat_short = {}
for cid, name in cat_id_to_name.items():
    parts = name.replace("Corn", "Maize").split("_")
    if len(parts) >= 2 and parts[-1] in ("Healthy",):
        short = parts[-1]
    elif len(parts) >= 2:
        short = " ".join(parts[1:])
    else:
        short = name
    cat_short[cid] = short.replace("_", " ")

COLORS = [
    "#FF6B6B","#4ECDC4","#45B7D1","#96CEB4","#FFEAA7",
    "#DDA0DD","#98D8C8","#F7DC6F","#BB8FCE","#85C1E9",
    "#F0B27A","#82E0AA","#F1948A","#85929E","#73C6B6",
    "#E59866","#AED6F1","#D7BDE2","#A3E4D7","#FAD7A0",
    "#ABEBC6","#F5CBA7","#D5DBDB"
]
cat_color = {cid: COLORS[i % len(COLORS)] for i, cid in enumerate(sorted(cat_id_to_name.keys()))}

annots_by_img = {}
for ann in coco["annotations"]:
    annots_by_img.setdefault(ann["image_id"], []).append(ann)

img_scores = [(len(anns) * len(set(a["category_id"] for a in anns)), img_id, anns)
              for img_id, anns in annots_by_img.items()]
img_scores.sort(reverse=True)
selected = random.sample(img_scores[:10], 6)

def draw_bboxes(img_path, anns, out_path):
    img = Image.open(img_path).convert("RGB")
    w_orig, h_orig = img.size
    scale = min(1000 / w_orig, 750 / h_orig)
    img = img.resize((int(w_orig * scale), int(h_orig * scale)), Image.LANCZOS)
    w, h = img.size
    draw = ImageDraw.Draw(img)
    try:
        font = ImageFont.truetype("/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf", 13)
    except:
        font = ImageFont.load_default()

    for ann in anns:
        cat_name = cat_id_to_name[ann["category_id"]]
        color = cat_color[ann["category_id"]]
        x, y, bw, bh = ann["bbox"]
        x, y, bw, bh = x * scale, y * scale, bw * scale, bh * scale
        draw.rectangle([x, y, x + bw, y + bh], outline=color, width=3)

        label = cat_short[ann["category_id"]]
        bbox_text = draw.textbbox((x, y), label, font=font)
        tw = bbox_text[2] - bbox_text[0]
        th = bbox_text[3] - bbox_text[1]
        draw.rectangle([x, y - th - 4, x + tw + 6, y], fill=color)
        draw.text((x + 3, y - th - 2), label, fill="#1a1a2e", font=font)
    img.save(out_path, quality=92)

detection_entries = []
for _, img_id, anns in selected:
    fname = coco["images"][img_id - 1]["file_name"] if img_id <= len(coco["images"]) else f"id_{img_id}.jpg"
    # lookup by id
    fname = None
    for img_info in coco["images"]:
        if img_info["id"] == img_id:
            fname = img_info["file_name"]
            break
    if not fname:
        continue
    src_path = f"{IMG_DIR}/{fname}"
    if not os.path.exists(src_path):
        continue
    stem = os.path.splitext(fname)[0]
    out_path = f"{OUT_DIR}/detections/{stem}_det.jpg"
    draw_bboxes(src_path, anns, out_path)
    cats = [cat_id_to_name[a["category_id"]] for a in anns]
    detection_entries.append({
        "image": f"detections/{stem}_det.jpg",
        "image_id": stem,
        "categories": list(set(cats)),
        "bbox_count": len(anns)
    })

with open(f"{OUT_DIR}/detections/index.json", "w") as f:
    json.dump(detection_entries, f, indent=2)
print(f"Detection images: {len(detection_entries)}")

# ── 2. VQA Sample Pairs ────────────────────────────────────────
vqa = json.load(open("dataset/ghana_agri_vqa.json"))

# Pick one image per crop with all 3 QA types
by_crop = {}
for e in vqa:
    by_crop.setdefault(e["crop"], {}).setdefault(e["image_path"], []).append(e)

pairs_out = []
for crop in ["maize", "pepper", "tomato"]:
    if crop not in by_crop:
        continue
    img_path = list(by_crop[crop].keys())[0]
    entries = by_crop[crop][img_path]
    stem = os.path.splitext(os.path.basename(img_path))[0]
    pairs_out.append({
        "image": f"detections/{stem}_det.jpg" if os.path.exists(f"{OUT_DIR}/detections/{stem}_det.jpg") else img_path,
        "image_raw": img_path,
        "crop": crop,
        "pairs": [
            {
                "type": e["question_type"],
                "question": e["question"],
                "answer": e["answer"] if isinstance(e["answer"], str) else e["answer"].get("text", str(e["answer"])),
                "question_tw": e["i18n"].get("question_tw", ""),
            }
            for e in entries
        ]
    })

# Also pick more varied pairs across different images
all_samples = random.sample(vqa, min(12, len(vqa)))
extra_pairs = []
for e in all_samples:
    img_path = e["image_path"]
    stem = os.path.splitext(os.path.basename(img_path))[0]
    extra_pairs.append({
        "image_raw": img_path,
        "image": f"detections/{stem}_det.jpg" if os.path.exists(f"{OUT_DIR}/detections/{stem}_det.jpg") else "",
        "crop": e["crop"],
        "type": e["question_type"],
        "question": e["question"],
        "answer": e["answer"] if isinstance(e["answer"], str) else e["answer"].get("text", str(e["answer"])),
        "question_tw": e["i18n"].get("question_tw", ""),
    })

with open(f"{OUT_DIR}/pairs/samples.json", "w") as f:
    json.dump({"by_crop": pairs_out, "extra": extra_pairs}, f, indent=2)
print(f"VQA sample pairs: {len(pairs_out)} crops + {len(extra_pairs)} extra")

# ── 3. Dataset Statistics ──────────────────────────────────────
# Class distribution
class_counts = Counter()
for ann in coco["annotations"]:
    class_counts[cat_id_to_name[ann["category_id"]]] += 1

crop_cats = {"Maize": 0, "Pepper": 0, "Tomato": 0, "Healthy": 0}
for cat_name, count in class_counts.items():
    if "Healthy" in cat_name:
        crop_cats["Healthy"] += count
    elif "Corn" in cat_name:
        crop_cats["Maize"] += count
    elif "Pepper" in cat_name:
        crop_cats["Pepper"] += count
    elif "Tomato" in cat_name:
        crop_cats["Tomato"] += count

vqa_counts = Counter(e["question_type"] for e in vqa)
vqa_crop = Counter(e["crop"] for e in vqa)

stats = {
    "total_images": len(coco["images"]),
    "total_annotations": len(coco["annotations"]),
    "total_classes": len(coco["categories"]),
    "vqa_pairs": len(vqa),
    "vqa_images": len(set(e["image_path"] for e in vqa)),
    "class_distribution": dict(class_counts.most_common()),
    "crop_distribution": dict(crop_cats),
    "vqa_type_distribution": dict(vqa_counts),
    "vqa_crop_distribution": dict(vqa_crop),
    "splits": {
        "train": {"images": 3921, "annotations": 32950},
        "valid": {"images": 490, "annotations": 4113},
        "test": {"images": 491, "annotations": 3966}
    },
    "coco_splits": {
        "train": len(json.load(open(f"{COCO_DIR}/train.json"))["images"]),
        "valid": len(json.load(open(f"{COCO_DIR}/valid.json"))["images"]),
        "test": len(json.load(open(f"{COCO_DIR}/test.json"))["images"]),
    }
}

with open(f"{OUT_DIR}/assets/stats.json", "w") as f:
    json.dump(stats, f, indent=2)
print(f"Stats saved")

# ── 4. Copy sample raw images for the landing page ─────────────
os.makedirs(f"{OUT_DIR}/images", exist_ok=True)
for crop, img_key in [("maize", "id_4tkt92"), ("pepper", "id_3g2vbe"), ("tomato", "id_6ftfzm")]:
    src = f"{IMG_DIR}/{img_key}.jpg"
    if os.path.exists(src):
        img = Image.open(src).convert("RGB")
        w, h = img.size
        scale = min(600 / w, 450 / h)
        img = img.resize((int(w * scale), int(h * scale)), Image.LANCZOS)
        img.save(f"{OUT_DIR}/images/{crop}_sample.jpg", quality=90)
        print(f"  Copied {crop} sample")

print("All assets generated!")
