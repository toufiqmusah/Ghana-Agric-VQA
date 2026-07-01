import re

with open('ghana-agricVQA/index.html', 'r') as f:
    html = f.read()

# 1. Replace QA CSS
old_css = '''    .showcase-pairs { display: flex; flex-direction: column; gap: 0.9rem; }
    .qa-item {
      background: var(--white);
      border: 1px solid var(--slate-100);
      border-radius: 10px;
      padding: 1.15rem 1.25rem;
      border-left: 4px solid var(--green-500);
      box-shadow: var(--shadow);
    }
    .qa-item.action { border-left-color: var(--earth-500); }
    .qa-item.prevention { border-left-color: #3b82f6; }
    .qa-item .q-type {
      font-size: 0.7rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 1px;
      color: var(--green-600);
      margin-bottom: 0.1rem;
    }
    .qa-item.action .q-type { color: var(--earth-500); }
    .qa-item.prevention .q-type { color: #3b82f6; }
    .qa-item .question { font-weight: 600; font-size: 0.88rem; line-height: 1.4; }
    .qa-item .answer { font-size: 0.83rem; color: var(--slate-600); margin-top: 0.3rem; line-height: 1.5; }'''

new_css = '''    .showcase-pairs { display: flex; flex-direction: column; gap: 0.9rem; }
    .qa-item {
      background: var(--white);
      border: 1px solid var(--slate-100);
      border-radius: 14px;
      padding: 1.1rem 1.25rem;
      box-shadow: 0 2px 12px rgba(0,0,0,0.04);
    }
    .qa-item .q-text {
      background: #e8f5e9;
      padding: 0.55rem 0.9rem;
      border-radius: 12px 12px 4px 12px;
      font-size: 0.9rem;
      font-weight: 500;
      line-height: 1.45;
      color: #1b5e20;
      margin-bottom: 0.5rem;
      display: inline-block;
      max-width: 95%;
    }
    .qa-item.action .q-text { background: #fff3e0; color: #e65100; }
    .qa-item.prevention .q-text { background: #e3f2fd; color: #0d47a1; }
    .qa-item .q-label {
      font-size: 0.62rem;
      font-weight: 700;
      text-transform: uppercase;
      letter-spacing: 0.8px;
      color: var(--green-600);
      margin-bottom: 0.15rem;
    }
    .qa-item.action .q-label { color: var(--earth-500); }
    .qa-item.prevention .q-label { color: #1976d2; }
    .qa-item .a-text {
      padding: 0.25rem 0.2rem 0 0.2rem;
      font-size: 0.85rem;
      color: var(--slate-600);
      line-height: 1.55;
    }'''

assert old_css in html, "old_css not found"
html = html.replace(old_css, new_css)
print("1. CSS replaced")

# 2. Replace all VQA pair text to sound more natural

replacements = [
    # Maize
    ("'You have Corn Common Rust and Corn Cercospora Leaf Spot. Look for reddish-brown spots on top (Rust) and gray long lesions between the veins (Cercospora). Both are fungal diseases.'",
     "'You see those reddish-brown spots and long gray patches on your maize leaves? That is Common Rust and Cercospora Leaf Spot. Both are fungal and will spread if you do nothing.'"),
    ("'Prune infected leaves to improve airflow. Apply a fungicide like chlorothalonil immediately. Remove severely infected plants to prevent spread to healthy ones.'",
     "'Cut off the worst-affected leaves and burn them. Spray with chlorothalonil or mancozeb — cover both sides of the leaves. If a plant is badly infected, pull it out before it spreads to neighbours.'"),
    ("'Remove crop residue after harvest and plant resistant varieties. Rotate maize with non-host crops like cassava to reduce infection pressure.'",
     "'After harvest, clear the field — do not leave old stalks standing. Plant a different crop like cassava or groundnuts in that spot next season. Use certified seed if you can find it.'"),
    # Pepper
    ("'This is Pepper Leaf Curl disease, very common in Ghana. The young leaves at the top curl upward and the plant is stunted. Caused by a whitefly-transmitted virus.'",
     "'That is Pepper Leaf Curl — and it is everywhere in Ghana right now. See how the top young leaves are curling up like a spoon? The whole plant will stay small. Small whiteflies spread this virus.'"),
    ("'There is no chemical cure for this virus. Remove and burn infected plants. Control whiteflies with neem oil or insecticidal soap to protect remaining plants.'",
     "'Nothing will cure this once the plant has it. Your best move: pull out the sick plants, bag them, and bury them away from the field. Spray the rest with neem oil to keep whiteflies off.'"),
    ("'Use certified resistant pepper varieties. Cover young plants with netting to exclude whiteflies. Plant maize as a barrier crop around your pepper field.'",
     "'Next time, buy pepper seedlings from a trusted source — not market-saved seed. Cover young plants with fine netting for the first month. Plant a few rows of maize around the field; whiteflies do not like crossing it.'"),
    # Tomato
    ("'This looks like Early Blight, caused by Alternaria solani. Dark brown spots with concentric rings on lower leaves — a target-board pattern with yellow halos.'",
     "'That is Early Blight — a fungus. Look at the lower leaves: dark brown spots with rings inside, like a target. The leaves around the spots turn yellow. It always starts at the bottom and works up.'"),
    ("'Remove the most affected lower leaves. Apply chlorothalonil or mancozeb every 7-10 days. Water at the base, not on leaves, to reduce fungal spread.'",
     "'Start by stripping off the bottom leaves that have spots — do not leave them on the ground. Spray with chlorothalonil or mancozeb every week. When you water, pour at the base, not over the leaves.'"),
    ("'Rotate crops — avoid tomatoes in the same spot for two years. Use resistant varieties. Mulch around plants to prevent soil splash onto lower leaves.'",
     "'Do not plant tomatoes in the same place two years running — the fungus stays in the soil. Put dry grass or plastic mulch around the plants to stop rain from splashing soil onto the leaves.'"),
]

for old, new in replacements:
    assert old in html, f"Replacement not found: {old[:50]}..."
    html = html.replace(old, new)
    print(f"  Replaced: {old[:40]}...")

# 3. Update renderShowcase to use new class names
old_render = '''          <div class=\"qa-item ${p.type}\">
            <div class=\"q-type\">${typeLabels[p.type] || p.type}</div>
            <div class=\"question\">${p.question}</div>
            <div class=\"answer\">${p.answer}</div>
          </div>'''

new_render = '''          <div class=\"qa-item ${p.type}\">
            <div class=\"q-label\">${typeLabels[p.type] || p.type}</div>
            <div class=\"q-text\">${p.question}</div>
            <div class=\"a-text\">${p.answer}</div>
          </div>'''

assert old_render in html, "render template not found"
html = html.replace(old_render, new_render)
print("3. Render template updated")

# 4. Update type labels
html = html.replace(
    "const typeLabels = { identification: '🤔 IDENTIFICATION', action: '🔧 ACTION', prevention: '🛡️ PREVENTION' };",
    "const typeLabels = { identification: '🔍 IDENTIFICATION', action: '🔧 ACTION', prevention: '🛡️ PREVENTION' };"
)
print("4. Type labels updated")

with open('ghana-agricVQA/index.html', 'w') as f:
    f.write(html)

print("\nAll done!")
