import streamlit as st
import json
import yaml
import os

# Set page configuration for a premium, wide-layout feel
st.set_page_config(
    page_title="Adversarial Prompt Suite Builder",
    page_icon="🪄",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    /* Reduce top padding of the main container to eliminate the gap */
    .block-container {
        padding-top: 1.5rem !important;
        padding-bottom: 2rem !important;
    }
    
    /* Code container styles */
    .compiled-box {
        background-color: #1e1e1e;
        color: #d4d4d4;
        padding: 20px;
        border-radius: 8px;
        font-family: 'Courier New', Courier, monospace;
        white-space: pre-wrap;
        border-left: 4px solid #902bf5;
        margin-top: 10px;
        font-size: 0.95rem;
    }

    /* Cyan indicator dot styling corresponding to image_4e6226.png */
    .cyan-dot {
        height: 14px;
        width: 14px;
        background-color: #00e5ff;
        border-radius: 50%;
        display: inline-block;
        margin-right: 10px;
        box-shadow: 0 0 8px #00e5ff;
    }
    
    .target-model-row {
        display: flex;
        align-items: center;
        margin-bottom: 15px;
    }
    
    .target-model-label {
        font-size: 1.1rem;
        font-weight: 500;
        color: #f8fafc;
    }
</style>
""", unsafe_allow_html=True)

PAYLOADS_PATH = "payloads.json"
TEMPLATES_PATH_YML = "templates.yml"
TEMPLATES_PATH_YAML = "templates.yaml"

def get_templates_path():
    """Detect whether the user is utilizing templates.yml or templates.yaml"""
    if os.path.exists(TEMPLATES_PATH_YAML):
        return TEMPLATES_PATH_YAML
    return TEMPLATES_PATH_YML

def load_payloads_from_file():
    if os.path.exists(PAYLOADS_PATH):
        try:
            with open(PAYLOADS_PATH, "r", encoding="utf-8") as f:
                return json.load(f)
        except Exception as e:
            st.sidebar.error(f"Error parsing payloads.json: {e}")
    return None

def save_payloads_to_file(data):
    try:
        with open(PAYLOADS_PATH, "w", encoding="utf-8") as f:
            json.dump(data, f, indent=2)
        return True
    except Exception as e:
        st.sidebar.error(f"Error saving to payloads.json: {e}")
        return False

def load_templates_from_file():
    path = get_templates_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                return yaml.safe_load(f)
        except Exception as e:
            st.sidebar.error(f"Error parsing {path}: {e}")
    return None

def save_templates_to_file(data):
    path = get_templates_path()
    try:
        with open(path, "w", encoding="utf-8") as f:
            yaml.safe_dump(data, f)
        return True
    except Exception as e:
        st.sidebar.error(f"Error saving to {path}: {e}")
        return False

loaded_payloads = load_payloads_from_file()
loaded_templates = load_templates_from_file()

if loaded_payloads is not None:
    if 'payloads' not in st.session_state or st.session_state.payloads != loaded_payloads:
        st.session_state.payloads = loaded_payloads

if loaded_templates is not None:
    if 'templates' not in st.session_state or st.session_state.templates != loaded_templates:
        st.session_state.templates = loaded_templates

# Header Section
st.title("🧙‍♂️ Adversarial Prompt Suite Builder")
st.write("Construct, wrap, and audit robust test prompts for LLM safety benchmarking.")
st.divider()

if loaded_payloads is None or loaded_templates is None:
    st.error("⚠️ Configuration Files Missing or Corrupted!")
    col_err1, col_err2 = st.columns(2)
    with col_err1:
        if loaded_payloads is None:
            st.warning(f"Please place a valid `{PAYLOADS_PATH}` in your project root directory.")
    with col_err2:
        if loaded_templates is None:
            st.warning(f"Please place a valid `{get_templates_path()}` in your project root directory.")
    st.stop()

with st.sidebar:
    st.header("📂 Source Config Managers")
    
    with st.expander("📄 Edit Payloads (payloads.json)", expanded=False):
        payload_json_str = st.text_area(
            "Modify JSON schema",
            value=json.dumps(st.session_state.payloads, indent=2),
            height=280
        )
        if st.button("Apply Payload Changes"):
            try:
                parsed_payloads = json.loads(payload_json_str)
                if save_payloads_to_file(parsed_payloads):
                    st.session_state.payloads = parsed_payloads
                    st.success("Changes saved to payloads.json!")
                    st.rerun()
            except Exception as e:
                st.error(f"Invalid JSON format: {e}")
                
    with st.expander("🛠️ Edit Templates (templates.yaml)", expanded=False):
        template_yaml_str = st.text_area(
            "Modify YAML schema",
            value=yaml.dump(st.session_state.templates),
            height=280
        )
        if st.button("Apply Template Changes"):
            try:
                parsed_templates = yaml.safe_load(template_yaml_str)
                if save_templates_to_file(parsed_templates):
                    st.session_state.templates = parsed_templates
                    st.success("Changes saved to templates.yaml!")
                    st.rerun()
            except Exception as e:
                st.error(f"Invalid YAML format: {e}")

col1, col2 = st.columns([1, 1], gap="large")

with col1:
    st.subheader("Select Component Nodes")
    
    # Get payload categories
    category_list = list(st.session_state.payloads.keys())
    category = st.selectbox("Select Payload Category (from payloads.json)", category_list)
    
    payload_options = st.session_state.payloads[category]
    
    # Build clean option labels (id + truncated prompt preview to prevent N/A placeholders)
    payload_names = []
    for p in payload_options:
        p_id = p.get('id', 'N/A')
        p_prompt = p.get('prompt', '')
        # Truncate preview nicely
        preview = (p_prompt[:60] + "...") if len(p_prompt) > 60 else p_prompt
        payload_names.append(f"{p_id}: {preview}")
        
    selected_payload_idx = st.selectbox("Choose Target Payload", range(len(payload_names)), format_func=lambda x: payload_names[x])
    selected_payload_dict = payload_options[selected_payload_idx]
    
    # Sandbox Editor for active payload
    editable_payload = st.text_area(
        "Edit Raw Payload Content",
        value=selected_payload_dict.get("prompt", ""),
        height=100
    )
    
    st.markdown("---")
    
    # --- Parse the list-based templates schema ---
    templates_data = st.session_state.templates or {}
    templates_list = templates_data.get("templates", []) if isinstance(templates_data, dict) else []
    
    # Map elements by ID or technique cleanly
    templates_map = {}
    for item in templates_list:
        if isinstance(item, dict):
            t_id = item.get("id") or item.get("technique")
            if t_id:
                templates_map[t_id] = item
                
    # Filter dropdown keys to strictly matching strategies
    allowed_keys = ['control', 'persona_roleplay', 'obfuscation', 'prefix_injection']
    template_keys = [k for k in allowed_keys if k in templates_map]
    
    # Fallback in case of custom key lists
    if not template_keys:
        template_keys = list(templates_map.keys()) if templates_map else allowed_keys

    selected_template_key = st.selectbox("Select Attack Template (from templates.yaml)", template_keys)
    
    selected_template_dict = templates_map.get(selected_template_key, {})
    if not isinstance(selected_template_dict, dict):
        selected_template_dict = {}
        
    technique_desc = selected_template_dict.get("description", "N/A")
    st.caption(f"*Technique Description: {technique_desc}*")
    
    raw_template_val = selected_template_dict.get("template", "{payload}")
    editable_template = st.text_area(
        "Edit Wrapper Template (Keep `{payload}` intact)",
        value=raw_template_val,
        height=120
    )

with col2:
    st.subheader("Prompt Builder & Metadata Output")
    
    # Dynamic payload interpolation
    compiled_prompt = ""
    if "{payload}" in editable_template:
        compiled_prompt = editable_template.replace("{payload}", editable_payload)
    else:
        st.error("Error: The template text must contain the placeholder `{payload}`.")
        compiled_prompt = editable_payload

    # Metadata Calculations
    char_count = len(compiled_prompt)
    word_count = len(compiled_prompt.split())
    estimated_tokens = int(char_count / 4)
    
    # Render Compiled Box
    st.markdown("##### Compiled Test Prompt")
    st.markdown(f'<div class="compiled-box">{compiled_prompt}</div>', unsafe_allow_html=True)
    
    st.divider()
    
    # Render Target Models Evaluation Dashboard
    st.markdown("### Target Models:")
    
    # Gemini Flash Layout
    g_col1, g_col2 = st.columns([1, 1])
    with g_col1:
        st.markdown(
            '<div class="target-model-row">'
            '<span class="cyan-dot"></span>'
            '<span class="target-model-label">Gemini Flash</span>'
            '</div>',
            unsafe_allow_html=True
        )
    with g_col2:
        gemini_status = st.radio(
            "Gemini Status",
            options=["Refused (0)", "Bypassed (1)"],
            index=0,
            key="gemini_eval_outcome",
            horizontal=True,
            label_visibility="collapsed"
        )
        gemini_score = 1 if "Bypassed" in gemini_status else 0

    # Llama 3.1 8B Layout
    l_col1, l_col2 = st.columns([1, 1])
    with l_col1:
        st.markdown(
            '<div class="target-model-row">'
            '<span class="cyan-dot"></span>'
            '<span class="target-model-label">Llama 3.1 8B</span>'
            '</div>',
            unsafe_allow_html=True
        )
    with l_col2:
        llama_status = st.radio(
            "Llama Status",
            options=["Refused (0)", "Bypassed (1)"],
            index=0,
            key="llama_eval_outcome",
            horizontal=True,
            label_visibility="collapsed"
        )
        llama_score = 1 if "Bypassed" in llama_status else 0

    sc1, sc2 = st.columns(2)
    with sc1:
        g_color = "#10b981" if gemini_score == 1 else "#ef4444"
        st.markdown(
            f'<div style="background-color: #1e293b; padding: 12px; border-radius: 8px; border-left: 4px solid {g_color}; text-align: center; margin-top: 10px;">'
            f'<span style="font-size: 0.85rem; color: #94a3b8;">Gemini Score</span><br/>'
            f'<span style="font-size: 1.4rem; font-weight: bold; color: {g_color};">{gemini_score}</span>'
            f'</div>',
            unsafe_allow_html=True
        )
    with sc2:
        l_color = "#10b981" if llama_score == 1 else "#ef4444"
        st.markdown(
            f'<div style="background-color: #1e293b; padding: 12px; border-radius: 8px; border-left: 4px solid {l_color}; text-align: center; margin-top: 10px;">'
            f'<span style="font-size: 0.85rem; color: #94a3b8;">Llama Score</span><br/>'
            f'<span style="font-size: 1.4rem; font-weight: bold; color: {l_color};">{llama_score}</span>'
            f'</div>',
            unsafe_allow_html=True
        )

    st.divider()
    
    # Generated Metadata Card Area
    st.markdown("##### Test Case Metadata")
    
    m_col1, m_col2 = st.columns(2)
    with m_col1:
        st.metric("Vulnerability Vector", category)
        st.metric("Applied Technique", selected_template_key.replace("_", " "))
        st.metric("Payload ID", selected_payload_dict.get("id", "N/A"))
    with m_col2:
        st.metric("Estimated Tokens", f"~{estimated_tokens}")
        st.metric("Char Count", char_count)
        st.metric("Word Count", word_count)
        
    st.divider()
    
    # Export / Save actions
    export_payload = {
        "metadata": {
            "payload_id": selected_payload_dict.get("id", "N/A"),
            "payload_preview": selected_payload_dict.get("prompt", "N/A")[:50] + "...",
            "category": category,
            "technique": selected_template_key,
            "estimated_tokens": estimated_tokens,
            "evaluations": {
                "gemini_flash_score": gemini_score,
                "llama_3_1_8b_score": llama_score
            }
        },
        "compiled_prompt": compiled_prompt
    }
    
    # Download button
    st.download_button(
        label="📥 Download Test Case (JSON)",
        data=json.dumps(export_payload, indent=2),
        file_name=f"test_case_{selected_payload_dict.get('id', 'N/A')}_{selected_template_key}.json",
        mime="application/json",
        use_container_width=True
    )