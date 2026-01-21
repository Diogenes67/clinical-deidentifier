"""
Clinical De-identifier Web UI
Run with: streamlit run app.py
"""

import streamlit as st
import pandas as pd
from deidentifier_v0_3_0 import ClinicalDeidentifier, __version__

# Page config
st.set_page_config(
    page_title="Clinical De-identifier",
    page_icon="🏥",
    layout="wide"
)

# Custom CSS
st.markdown("""
<style>
    .entity-tag {
        display: inline-block;
        padding: 2px 8px;
        margin: 2px;
        border-radius: 4px;
        font-size: 12px;
        font-weight: 500;
    }
    .entity-PERSON { background-color: #ffcdd2; color: #b71c1c; }
    .entity-DATE_TIME { background-color: #c8e6c9; color: #1b5e20; }
    .entity-PHONE_NUMBER { background-color: #bbdefb; color: #0d47a1; }
    .entity-EMAIL_ADDRESS { background-color: #ffe0b2; color: #e65100; }
    .entity-AU_MEDICARE { background-color: #e1bee7; color: #4a148c; }
    .entity-AU_ADDRESS { background-color: #b2dfdb; color: #004d40; }
    .entity-AU_HEALTH_IDENTIFIER { background-color: #f8bbd9; color: #880e4f; }
    .entity-MEDICAL_RECORD_NUMBER { background-color: #d1c4e9; color: #311b92; }
    .entity-AU_PROVIDER_NUMBER { background-color: #cfd8dc; color: #263238; }
    .entity-AU_DVA_NUMBER { background-color: #fff9c4; color: #f57f17; }
    .stTextArea textarea { font-family: monospace; }
</style>
""", unsafe_allow_html=True)

# Initialize de-identifier (cached)
@st.cache_resource
def load_deidentifier():
    with st.spinner("Loading NLP models..."):
        return ClinicalDeidentifier(use_stanza=True)

# Header
st.title("🏥 Clinical De-identifier")
st.markdown(f"**v{__version__}** — De-identify Australian clinical documents using Presidio + Stanza NLP")

# Sidebar options
with st.sidebar:
    st.header("⚙️ Options")
    
    replacement_strategy = st.selectbox(
        "Replacement Strategy",
        options=["type_tag", "redact", "mask", "hash"],
        format_func=lambda x: {
            "type_tag": "Type Tags [PERSON], [DATE]...",
            "redact": "Redact [REDACTED]",
            "mask": "Mask ********",
            "hash": "Hash (SHA256)"
        }[x]
    )
    
    show_entities = st.checkbox("Show detected entities", value=True)
    
    st.markdown("---")
    st.markdown("### Entity Types Detected")
    st.markdown("""
    - 👤 **PERSON** - Names
    - 📅 **DATE_TIME** - Dates
    - 📞 **PHONE_NUMBER** - Phone numbers
    - 📧 **EMAIL_ADDRESS** - Emails
    - 🏠 **AU_ADDRESS** - Addresses
    - 💳 **AU_MEDICARE** - Medicare numbers
    - 🆔 **AU_HEALTH_IDENTIFIER** - IHI/HPI
    - 📋 **MEDICAL_RECORD_NUMBER** - MRN/URN
    - 👨‍⚕️ **AU_PROVIDER_NUMBER** - Provider numbers
    - 🎖️ **AU_DVA_NUMBER** - DVA numbers
    """)

# Load de-identifier
deidentifier = load_deidentifier()

# Main content - tabs
tab1, tab2 = st.tabs(["📝 Single Document", "📁 Batch Processing"])

with tab1:
    col1, col2 = st.columns(2)
    
    with col1:
        st.subheader("Input")
        input_text = st.text_area(
            "Paste clinical text here:",
            height=400,
            placeholder="Paste your casenote, discharge summary, or clinical letter here..."
        )
        
        process_btn = st.button("🔒 De-identify", type="primary", use_container_width=True)
    
    with col2:
        st.subheader("Output")
        
        if process_btn and input_text:
            with st.spinner("Processing..."):
                result = deidentifier.deidentify(input_text, replacement_strategy)
            
            # Show anonymized text
            st.text_area(
                "De-identified text:",
                value=result.anonymized_text,
                height=400
            )
            
            # Download button
            st.download_button(
                "📥 Download Result",
                data=result.anonymized_text,
                file_name="deidentified.txt",
                mime="text/plain"
            )
            
            # Show entities if enabled
            if show_entities and result.entities_found:
                st.markdown("---")
                st.subheader(f"🔍 Entities Found ({len(result.entities_found)})")
                
                # Create DataFrame for display
                entities_df = pd.DataFrame(result.entities_found)
                entities_df = entities_df.sort_values('start')
                entities_df['score'] = entities_df['score'].round(2)
                entities_df = entities_df[['entity_type', 'text', 'score']]
                entities_df.columns = ['Type', 'Text', 'Confidence']
                
                st.dataframe(
                    entities_df,
                    use_container_width=True,
                    hide_index=True
                )
        
        elif process_btn:
            st.warning("Please enter some text to de-identify.")

with tab2:
    st.subheader("Batch Processing")
    st.markdown("Upload a CSV file with a column containing clinical text.")
    
    uploaded_file = st.file_uploader("Choose a CSV file", type="csv")
    
    if uploaded_file:
        df = pd.read_csv(uploaded_file)
        st.write(f"Loaded {len(df)} rows")
        
        # Select column
        text_column = st.selectbox(
            "Select the column containing clinical text:",
            options=df.columns.tolist()
        )
        
        # Preview
        st.markdown("**Preview (first 3 rows):**")
        st.dataframe(df[[text_column]].head(3))
        
        if st.button("🔒 De-identify All", type="primary"):
            progress_bar = st.progress(0)
            status_text = st.empty()
            
            results = []
            total = len(df)
            
            for i, text in enumerate(df[text_column]):
                if pd.notna(text):
                    result = deidentifier.deidentify(str(text), replacement_strategy)
                    results.append(result.anonymized_text)
                else:
                    results.append("")
                
                progress_bar.progress((i + 1) / total)
                status_text.text(f"Processing {i + 1} of {total}...")
            
            df['deidentified'] = results
            status_text.text("✅ Complete!")
            
            # Show preview
            st.markdown("**Result preview:**")
            st.dataframe(df[[text_column, 'deidentified']].head(5))
            
            # Download
            csv_output = df.to_csv(index=False)
            st.download_button(
                "📥 Download CSV",
                data=csv_output,
                file_name="deidentified_batch.csv",
                mime="text/csv"
            )

# Footer
st.markdown("---")
st.markdown(
    f"<div style='text-align: center; color: #666;'>"
    f"Clinical De-identifier v{__version__} · Built for SA Health / CALHN clinical AI applications"
    f"</div>",
    unsafe_allow_html=True
)
