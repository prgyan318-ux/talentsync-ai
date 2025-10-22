import streamlit as st
import pandas as pd
from datetime import datetime
import time
from backend.config import Config
from backend.document_processor import DocumentProcessor
from backend.interview_engine import InterviewEngine
from backend.data_manager import DataManager
from backend.llm_providers import LLMProvider
from backend.jd_manager import JDManager
from backend.reverse_matcher import ReverseMatcher

# Page configuration
st.set_page_config(
    page_title="TalentSync AI - Enhanced ATS Platform",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Initialize backend components
@st.cache_resource
def initialize_components():
    return {
        'config': Config(),
        'doc_processor': DocumentProcessor(),
        'interview_engine': InterviewEngine(),
        'data_manager': DataManager(),
        'llm_provider': LLMProvider(),
        'jd_manager': JDManager(),
        'reverse_matcher': ReverseMatcher()
    }

components = initialize_components()

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 1rem;
        border-radius: 10px;
        color: white;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background: #f8f9fa;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #667eea;
    }
    .jd-card {
        background: #e8f5e8;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #28a745;
        margin: 0.5rem 0;
    }
    .match-card {
        background: #fff3cd;
        padding: 1rem;
        border-radius: 8px;
        border-left: 4px solid #ffc107;
        margin: 0.5rem 0;
    }
    .chat-message {
        padding: 1rem;
        border-radius: 10px;
        margin: 0.5rem 0;
    }
    .user-message {
        background-color: #e3f2fd;
        border-left: 4px solid #2196f3;
    }
    .ai-message {
        background-color: #f3e5f5;
        border-left: 4px solid #9c27b0;
    }
</style>
""", unsafe_allow_html=True)

# Main header
st.markdown("""
<div class="main-header">
    <h1>TalentSync AI </h1>
</div>
""", unsafe_allow_html=True)

# Sidebar for model selection and stats
with st.sidebar:
    st.header("AI Model Selection")
    
    selected_model = st.selectbox(
        "Choose AI Model:",
        options=list(components['config'].SUPPORTED_MODELS.keys()),
        format_func=lambda x: f"{components['config'].SUPPORTED_MODELS[x]['name']} ({components['config'].SUPPORTED_MODELS[x]['provider']})"
    )
    
    model_info = components['config'].SUPPORTED_MODELS[selected_model]
    # st.info(f"**Selected:** {model_info['name']}\n**Provider:** {model_info['provider']}")
    
    st.markdown("---")
    st.header("📊 Quick Stats")
    
    # JD Stats
    all_jds = components['jd_manager'].get_all_jds()
    st.metric("Job Descriptions", len(all_jds))
    
    # Resume Stats
    if 'processed_candidates' in st.session_state:
        st.metric("Candidates Analyzed", len(st.session_state.processed_candidates))
        if st.session_state.processed_candidates:
            avg_score = sum([float(c['Match_Percentage'].replace('%', '')) for c in st.session_state.processed_candidates if c['Match_Percentage'] != 'Error']) / len(st.session_state.processed_candidates)
            # st.metric("Average Match Score", f"{avg_score:.1f}%")
    
    # Reverse matching stats
    if 'reverse_matches' in st.session_state:
        st.metric("JD Matches Found", len(st.session_state.reverse_matches))

# Main navigation with enhanced tabs
tab1, tab2, tab3, tab4, tab5 = st.tabs([
    "📋 JD Management", 
    "📊 Resume → JDs Analysis", 
    "📄 JD → Resumes Analysis", 
    "Interview", 
    "🤖 AI Assistant"
])


# Tab 1: JD Management
with tab1:
    st.header("📋 Job Description Management")
    st.write("Create, upload, and manage multiple job descriptions for comprehensive matching.")

    # JD Input Methods
    jd_input_method = st.radio(
        "Choose input method:",
        ["📝 Write/Paste JD", "📄 Upload File", "🔗 URL"],
        horizontal=True
    )

    if jd_input_method == "📝 Write/Paste JD":
        jd_title = st.text_input(
            "Job Title:",
            placeholder="e.g., Senior Python Developer",
            help="Enter a descriptive job title for the position."
        )
        jd_content = st.text_area(
            "Job Description Content:",
            height=300,
            placeholder="Paste or write the complete job description here, including responsibilities, requirements, and skills.",
            help="Provide the full job description text for analysis."
        )

        if st.button("Save Job Description", type="primary", key="save_jd_text"):
            if jd_content.strip():
                try:
                    jd_data = components['jd_manager'].add_jd_from_text(jd_content, jd_title)
                    st.success(f"✅ Job Description '{jd_data['title']}' saved successfully!")
                    st.rerun()
                except Exception as e:
                    st.error(f"❌ Error saving JD: {str(e)}")
            else:
                st.warning("⚠️ Please enter job description content")

    elif jd_input_method == "📄 Upload File":
        jd_title = st.text_input(
            "Job Title (optional):",
            placeholder="e.g., Data Scientist Role",
            help="Optionally provide a job title. If not provided, the title will be extracted from the file."
        )
        uploaded_jd_file = st.file_uploader(
            "Upload Job Description File",
            type=["pdf", "docx", "txt"],
            help="Supported formats: PDF, DOCX, TXT"
        )

        if uploaded_jd_file and st.button("📤 Process & Save JD", type="primary", key="save_jd_file"):
            try:
                with st.spinner("Processing job description file..."):
                    jd_data = components['jd_manager'].add_jd_from_file(uploaded_jd_file, jd_title)
                    st.success(f"✅ Job Description '{jd_data['title']}' processed and saved!")

                    # Show preview
                    with st.expander("📖 JD Content Preview"):
                        st.text_area("Extracted Content:", jd_data['content'], height=200, disabled=True)

                    st.rerun()
            except Exception as e:
                st.error(f"❌ Error processing file: {str(e)}")

    elif jd_input_method == "🔗 URL":
        jd_title = st.text_input(
            "Job Title (optional):",
            placeholder="e.g., Frontend Developer",
            help="Optionally provide a job title. If not provided, the title will be extracted from the URL content."
        )
        jd_url = st.text_input(
            "Job Description URL:",
            placeholder="e.g., https://company.com/careers/job-id or https://linkedin.com/jobs/view/123456",
            help="Enter a valid URL pointing to a job description page (e.g., company career page or LinkedIn job posting)."
        )

        if jd_url and st.button("🔍 Extract & Save JD", type="primary", key="save_jd_url"):
            if not jd_url.startswith(('http://', 'https://')):
                st.error("❌ Please enter a valid URL starting with http:// or https://")
            else:
                try:
                    with st.spinner("Extracting job description from URL..."):
                        jd_data = components['jd_manager'].add_jd_from_url(jd_url, jd_title)
                        st.success(f"✅ Job Description '{jd_data['title']}' extracted and saved!")

                        # Show preview
                        with st.expander("📖 JD Content Preview"):
                            st.text_area("Extracted Content:", jd_data['content'], height=200, disabled=True)

                        st.rerun()
                except Exception as e:
                    st.error(f"❌ Error extracting from URL: {str(e)}")
    
    st.subheader("📚 Existing Job Descriptions")
    
    if all_jds:
        # Search and filter
        search_term = st.text_input("🔍 Search JDs:", placeholder="Search by title or content...")
        
        filtered_jds = all_jds
        if search_term:
            filtered_jds = [
                jd for jd in all_jds 
                if search_term.lower() in jd['title'].lower() or 
                   search_term.lower() in jd['content'].lower()
            ]
        
        if filtered_jds:
            for jd in filtered_jds:
                with st.expander(f"📋 {jd['title']} ({jd['source']})"):
                    col1, col2, col3 = st.columns([2, 1, 1])
                    
                    with col1:
                        st.write(f"**ID:** {jd['id']}")
                        st.write(f"**Created:** {jd['created_at'][:19]}")
                        if 'url' in jd:
                            st.write(f"**URL:** {jd['url']}")
                        if 'filename' in jd:
                            st.write(f"**File:** {jd['filename']}")
                    
                    with col2:
                        st.write("**Parsed Data:**")
                        parsed = jd['parsed_data']
                        st.write(f"• Skills: {len(parsed['skills_mentioned'])}")
                        st.write(f"• Experience: {parsed['experience_required']}")
                        st.write(f"• Job Title: {parsed['job_title']}")
                    
                    with col3:
                        if st.button(f"🗑️ Delete", key=f"del_{jd['id']}"):
                            components['jd_manager'].delete_jd(jd['id'])
                            st.success("JD deleted!")
                            st.rerun()
                    
                    # Content preview
                    st.text_area(
                        "Content:", 
                        jd['content'], 
                        height=150, 
                        disabled=True,
                        key=f"content_{jd['id']}"
                    )
                    
                    # Skills found
                    if parsed['skills_mentioned']:
                        st.write(f"**Skills Found:** {', '.join(parsed['skills_mentioned'])}")
        else:
            st.info("No JDs match your search criteria")
        
        # Bulk actions
        # st.subheader("🔧 Bulk Actions")
        col1, col2 = st.columns(2)
        
        with col1:
            if st.button("🗑️ Clear All JDs", type="secondary"):
                components['jd_manager'].clear_all_jds()
                st.success("All JDs cleared!")
                st.rerun()
        
        with col2:
            # Export JDs
            if st.button("📥 Export All JDs", type="secondary"):
                jds_data = []
                for jd in all_jds:
                    jds_data.append({
                        'ID': jd['id'],
                        'Title': jd['title'],
                        'Source': jd['source'],
                        'Created': jd['created_at'],
                        'Content': jd['content'][:500] + "..." if len(jd['content']) > 500 else jd['content']
                    })
                
                df = pd.DataFrame(jds_data)
                csv_data = df.to_csv(index=False)
                
                st.download_button(
                    label="📄 Download JDs CSV",
                    data=csv_data,
                    file_name=f"job_descriptions_{datetime.now().strftime('%Y%m%d_%H%M%S')}.csv",
                    mime="text/csv"
                )
    else:
        st.info("No job descriptions added yet. Use the form above to add your first JD!")

# Tab 2: Resume → JDs Analysis (NEW)
with tab2:
    st.header("Resume → Multiple JDs Analysis")
    st.write("Upload a resume and find the best matching job descriptions from your JD library.")
    
    # Check if JDs exist
    all_jds = components['jd_manager'].get_all_jds()
    
    if not all_jds:
        st.warning("⚠️ No job descriptions found. Please add JDs in the 'JD Management' tab first.")
    else:
        st.success(f"✅ {len(all_jds)} job descriptions available for matching")
        
        # Resume upload for reverse matching
        st.subheader("📄 Upload Resume for Analysis")
        
        uploaded_resume = st.file_uploader(
            "Upload Resume (PDF, DOCX)",
            type=["pdf", "docx"],
            help="Upload a single resume to match against all job descriptions"
        )
        
        if uploaded_resume:
            st.success(f"✅ Resume '{uploaded_resume.name}' uploaded successfully!")
            
            # JD Selection for matching
            st.subheader("Select JDs for Matching")

            # tab1, col2 = st.columns()

            # with tab1:
                # Multi-select for JDs
            jd_options = {jd['id']: f"{jd['title']} ({jd['source']})" for jd in all_jds}
            selected_jd_ids = st.multiselect(
                    "Select Job Descriptions to match against:",
                    options=list(jd_options.keys()),
                    format_func=lambda x: jd_options[x],
                    default=list(jd_options.keys())  # Select all by default
                )
            
            # Analysis button
            if st.button("Analyze Resume Against Selected JDs", type="primary", use_container_width=True):
                if selected_jd_ids:
                    with st.spinner("Analyzing resume against job descriptions... This may take a few moments."):
                        
                        # Extract resume text and info
                        uploaded_resume.seek(0)
                        resume_text = components['doc_processor'].extract_text_from_pdf(uploaded_resume)
                        
                        # Get basic resume info using AI
                        analysis_prompt = """
                        Extract basic information from this resume:
                        
                        Name: [Extract full name]
                        Email: [Extract email]
                        Phone: [Extract phone]
                        Skills Mentioned: [List all skills, separated by commas]
                        Education: [Educational qualifications]
                        Years of Experience: [Total years of experience]
                        Companies Worked: [List companies, separated by commas]
                        """
                        
                        uploaded_resume.seek(0)
                        pdf_content = components['doc_processor'].input_pdf_setup_all_pages(uploaded_resume)
                        ai_response = components['doc_processor'].get_gemini_response_all_pages(
                            analysis_prompt, pdf_content, ""
                        )
                        
                        resume_info = components['doc_processor'].parse_candidate_info(ai_response)
                        resume_info['Filename'] = uploaded_resume.name
                        
                        # Get selected JDs
                        selected_jds = [jd for jd in all_jds if jd['id'] in selected_jd_ids]
                        
                        # Perform reverse matching
                        reverse_matches = components['reverse_matcher'].match_resume_to_multiple_jds(
                            resume_text, resume_info, selected_jds, selected_model
                        )
                        
                        # Store results
                        st.session_state.reverse_matches = reverse_matches
                        st.session_state.current_resume_info = resume_info
                        st.session_state.current_resume_text = resume_text
                        
                        st.success(f"🎉 Analysis complete! Found {len(reverse_matches)} job matches.")
                else:
                    st.warning("⚠️ Please select at least one job description for matching.")
        
        # Display results if available
        if 'reverse_matches' in st.session_state and st.session_state.reverse_matches:
            st.subheader("📈 Job Matching Results")
            
            resume_info = st.session_state.current_resume_info
            matches = st.session_state.reverse_matches
            
            # Candidate summary
            with st.expander("👤 Candidate Summary", expanded=True):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Name:** {resume_info['Name']}")
                    st.write(f"**Email:** {resume_info['Email']}")
                    st.write(f"**Phone:** {resume_info['Phone']}")
                with col2:
                    st.write(f"**Experience:** {resume_info['Years_of_Experience']}")
                    st.write(f"**Education:** {resume_info['Education']}")
                    st.write(f"**Key Skills:** {resume_info['Skills_Mentioned'][:100]}...")
            
            # Detailed results
            st.subheader("Detailed Match Analysis")
            
            for i, match in enumerate(matches, 1):
                with st.expander(f"#{i} {match['jd_title']} - {match['similarity_score']} match"):
                    # col1, col2 = st.columns(2)
                        st.write(f"**Job Title:** {match['jd_title']}")
                        st.write(f"**Source:** {match['jd_source']}")
                        st.write(f"**Similarity Score:** {match['similarity_score']}")
                        st.write(f"**Job Fit Score:** {match['job_fit_score']}")
                        st.write(f"**Recommendation:** {match['recommendation']}")
                        st.write(f"**Experience Match:** {match['experience_match']}")
                        st.write(f"**Education Match:** {match['education_match']}")
                        st.write(f"**Matching Skills:** {match['matching_skills']}")
                        st.write(f"**Missing Skills:** {match['missing_skills']}")
                        st.write(f"**Strengths:** {match['strengths']}")
                        # st.write(f"**Areas of Concern:** {match['concerns']}")
                        
            # Career recommendations
            st.subheader("Career Recommendations")
            
            if st.button("📊 Generate Career Guidance", type="secondary", use_container_width=True):
                with st.spinner("🤖 Generating personalized career recommendations..."):
                    career_advice = components['reverse_matcher'].generate_career_recommendations(
                        resume_info, matches, selected_model
                    )
                    
                    st.markdown("### 💡 Personalized Career Guidance")
                    st.markdown(career_advice)
                    
                    # Download career report
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    career_report = f"""
CAREER GUIDANCE REPORT
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

CANDIDATE: {resume_info['Name']}
EMAIL: {resume_info['Email']}

{career_advice}

DETAILED JOB MATCHES:
{'='*50}
"""
                    
                    for i, match in enumerate(matches, 1):
                        career_report += f"""
JOB MATCH #{i}: {match['jd_title']}
Similarity Score: {match['similarity_score']}
Job Fit Score: {match['job_fit_score']}
Recommendation: {match['recommendation']}
Missing Skills: {match['missing_skills']}
{'='*50}
"""
                    
                    st.download_button(
                        label="📄 Download Career Report",
                        data=career_report,
                        file_name=f"career_report_{resume_info['Name'].replace(' ', '_')}_{timestamp}.txt",
                        mime="text/plain"
                    )
            
            # Export results
            st.subheader("Export Results")
            
            col1, col2 = st.columns(2)
            
            with col1:
                # Create Excel export for reverse matches
                excel_data = []
                for match in matches:
                    excel_data.append({
                        'Rank': matches.index(match) + 1,
                        'Job_Title': match['jd_title'],
                        'JD_Source': match['jd_source'],
                        'Similarity_Score': match['similarity_score'],
                        'Job_Fit_Score': match['job_fit_score'],
                        'Recommendation': match['recommendation'],
                        'Matching_Skills': match['matching_skills'],
                        'Missing_Skills': match['missing_skills'],
                        'Experience_Match': match['experience_match'],
                        'Education_Match': match['education_match']
                    })
                
                df = pd.DataFrame(excel_data)
                csv_data = df.to_csv(index=False)
                
                timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                st.download_button(
                    label="📊 Download Matches CSV",
                    data=csv_data,
                    file_name=f"job_matches_{resume_info['Name'].replace(' ', '_')}_{timestamp}.csv",
                    mime="text/csv"
                )
            
            with col2:
                # Summary report
                summary_report = f"""
JOB MATCHING SUMMARY REPORT
Generated: {datetime.now().strftime("%Y-%m-%d %H:%M:%S")}

CANDIDATE: {resume_info['Name']}
EMAIL: {resume_info['Email']}
PHONE: {resume_info['Phone']}
EXPERIENCE: {resume_info['Years_of_Experience']}

ANALYSIS RESULTS:
- Total JDs Analyzed: {len(matches)}
- Best Match: {matches[0]['jd_title']} ({matches[0]['similarity_score']})
- Average Similarity: {sum([float(m['similarity_score'].replace('%', '')) for m in matches]) / len(matches):.1f}%

TOP 5 MATCHES:
"""
                
                for i, match in enumerate(matches[:5], 1):
                    summary_report += f"{i}. {match['jd_title']} - {match['similarity_score']} ({match['recommendation']})\n"
                
                st.download_button(
                    label="📄 Download Summary",
                    data=summary_report,
                    file_name=f"match_summary_{resume_info['Name'].replace(' ', '_')}_{timestamp}.txt",
                    mime="text/plain"
                )


with tab3:
    st.header("📄 Multiple Resumes → Job Description Analysis")
    st.write("Upload multiple resumes and rank them against a specific job description.")

    job_description = ""

    with st.expander("📋 Job Description Input", expanded=True):
        jd_source_method = st.radio(
            "Choose JD source:", 
            ["📚 Select from Library", "📝 Paste Text", "📄 Upload File", "🔗 URL"], 
            horizontal=True
        )

        if jd_source_method == "📚 Select from Library":
            all_jds = components['jd_manager'].get_all_jds()

            if all_jds:
                jd_options = {jd['id']: f"{jd['title']} ({jd['source']})" for jd in all_jds}
                selected_jd_id = st.selectbox(
                    "Select Job Description:",
                    options=list(jd_options.keys()),
                    format_func=lambda x: jd_options[x]
                )

                if selected_jd_id:
                    selected_jd = components['jd_manager'].get_jd_by_id(selected_jd_id)
                    job_description = selected_jd['content']
                    st.success(f"✅ Selected: {selected_jd['title']}")
            else:
                st.warning("⚠️ No job descriptions in library. Add some in the JD Management tab.")

        elif jd_source_method == "📝 Paste Text":
            job_description = st.text_area("Job Description:", height=200, placeholder="Paste the job description here...")

        elif jd_source_method == "📄 Upload File":
            uploaded_jd_file = st.file_uploader("Upload Job Description File", type=["pdf", "docx", "txt"])

            if uploaded_jd_file is not None:
                if uploaded_jd_file.type == "application/pdf":
                    job_description = components['doc_processor'].extract_text_from_pdf(uploaded_jd_file)
                elif uploaded_jd_file.type == "application/vnd.openxmlformats-officedocument.wordprocessingml.document":
                    job_description = components['doc_processor'].extract_text_from_docx(uploaded_jd_file)
                elif uploaded_jd_file.type == "text/plain":
                    job_description = str(uploaded_jd_file.read(), "utf-8")

                if job_description:
                    st.success("✅ Job description extracted successfully!")

        elif jd_source_method == "🔗 URL":
            url_input = st.text_input("Enter Job Description URL:", placeholder="https://example.com/job-description")

            if url_input and st.button("🔍 Extract from URL"):
                with st.spinner("Extracting job description from URL..."):
                    job_description = components['doc_processor'].extract_text_from_url(url_input)
                    if job_description:
                        st.success("✅ Job description extracted successfully!")
                        st.session_state.extract_text_from_url = job_description

            if 'extract_text_from_url' in st.session_state:
                job_description = st.session_state.extract_text_from_url

    # ✅ Place the JD Preview expander *outside* the above one
    if job_description:
        with st.expander("📖 JD Preview"):
            st.text_area("Job Description:", job_description, height=150, disabled=True)



    # Resume Upload Section (Same as original)
    st.subheader("📁 Resume Upload")
    uploaded_files = st.file_uploader(
        "Upload Resume(s) (PDF, DOCX supported)",
        type=["pdf", "docx"],
        accept_multiple_files=True,
        help="You can upload multiple resumes at once for batch processing"
    )
    
    if uploaded_files:
        st.success(f"✅ {len(uploaded_files)} resume(s) uploaded successfully!")
        with st.expander("📂 Uploaded Files"):
            for i, file in enumerate(uploaded_files):
                st.write(f"{i+1}. {file.name} ({file.size} bytes)")
    
    # Analysis Section (Enhanced)
    if st.button("Analyze All Resumes", type="primary", use_container_width=True):
        if uploaded_files and job_description.strip():
            with st.spinner("Analyzing resumes with AI... This may take a few moments."):
                
                # Same analysis logic as original but with enhanced display
                analysis_prompt = """
                You are an expert ATS (Applicant Tracking System) analyzer and HR professional. 
                Analyze the provided resume (ALL PAGES) against the job description and extract the following information in the exact format specified:

                **IMPORTANT**: Please provide the information in the following structured format:

                Name: [Extract full name from resume]
                Email: [Extract email address]
                Phone: [Extract phone number]
                Skills Mentioned: [List all technical and soft skills mentioned in the resume, separated by commas]
                Skills Matching JD: [List only the skills from resume that match the job description, separated by commas]
                Matching Skills Count: [Number of skills that match between resume and JD]
                Education: [Educational qualifications]
                Years of Experience: [Total years of professional experience]
                Companies Worked: [List of companies/organizations worked at, separated by commas]

                Please analyze ALL PAGES of the resume thoroughly and accurately. If any information is not available in the resume, mention "Not Available" for that field.
                """
                
                results = []
                progress_bar = st.progress(0)
                
                for i, uploaded_file in enumerate(uploaded_files):
                    try:
                        # st.write(f"Processing Resume {i+1}: {uploaded_file.name}")
                        
                        # Reset file pointer for PDF content extraction (ALL PAGES)
                        uploaded_file.seek(0)
                        pdf_content_all_pages = components['doc_processor'].input_pdf_setup_all_pages(uploaded_file)
                        
                        # Reset file pointer for text extraction (ALL PAGES)
                        uploaded_file.seek(0)
                        resume_text = components['doc_processor'].extract_text_from_pdf(uploaded_file)
                        
                        # Get AI response using ALL pages
                        response = components['doc_processor'].get_gemini_response_all_pages(analysis_prompt, pdf_content_all_pages, job_description)
                        
                        # Parse the response to extract structured information
                        candidate_info = components['doc_processor'].parse_candidate_info(response)
                        candidate_info['Filename'] = uploaded_file.name
                        candidate_info['AI_Response'] = response
                        candidate_info['Resume_Text'] = resume_text
                        
                        # Calculate TF-IDF similarity score
                        if resume_text and job_description:
                            similarity_score = components['doc_processor'].calculate_similarity_score(job_description, resume_text)
                            candidate_info['Match_Percentage'] = f"{similarity_score}%"
                        else:
                            candidate_info['Match_Percentage'] = "N/A"
                        
                        results.append(candidate_info)
                        # st.success(f"✅ Resume {i+1} processed successfully! (Match: {candidate_info['Match_Percentage']})")
                        
                        # Update progress
                        progress_bar.progress((i + 1) / len(uploaded_files))
                        
                    except Exception as e:
                        st.error(f"❌ Error processing {uploaded_file.name}: {str(e)}")
                        error_info = {
                            'Filename': uploaded_file.name,
                            'Name': 'Error',
                            'Email': 'Error',
                            'Phone': 'Error',
                            'Skills_Mentioned': 'Error',
                            'Skills_Matching_JD': 'Error',
                            'Matching_Skills_Count': 0,
                            'Education': 'Error',
                            'Years_of_Experience': 'Error',
                            'Companies_Worked': 'Error',
                            'Match_Percentage': 'Error',
                            'AI_Response': f"Error: {str(e)}",
                            'Resume_Text': ''
                        }
                        results.append(error_info)
                
                # Store results in session state
                st.session_state.processed_candidates = results
                st.session_state.job_description = job_description
                
                # Display results (Enhanced)
                st.success(f"Analysis complete! {len(results)} candidates processed.")
                
                # Top candidates section with enhanced display
                sorted_results = components['data_manager'].sort_candidates_by_score(results)
                
                # Detailed results table (Same as original)
                st.subheader("📊 Detailed Analysis Results")
                
                # Create summary DataFrame
                summary_data = []
                for result in results:
                    summary_data.append({
                        'Rank': sorted_results.index(result) + 1 if result in sorted_results else len(results),
                        'Filename': result['Filename'],
                        'Name': result['Name'],
                        'Email': result['Email'],
                        'Phone': result['Phone'],
                        'Education': result['Education'],
                        'Experience': result['Years_of_Experience'],
                        # 'Skills_Match_Count': result['Matching_Skills_Count'],
                        'Match %': result['Match_Percentage']
                    })
                
                summary_df = pd.DataFrame(summary_data)
                
                # Sort by match percentage
                summary_df['Match_Numeric'] = summary_df['Match %'].str.replace('%', '').str.replace('Error', '0').str.replace('N/A', '0').astype(float)
                summary_df = summary_df.sort_values('Match_Numeric', ascending=False)
                summary_df = summary_df.drop('Match_Numeric', axis=1)
                
                st.dataframe(summary_df, use_container_width=True)
                
                # Detailed candidate information (Same as original)
                st.subheader("📋 Detailed Candidate Profiles")
                for result in sorted_results:
                    with st.expander(f"👤 {result['Name']} ({result['Filename']}) - Match: {result['Match_Percentage']}"):
                        col1, col2 = st.columns(2)
                        
                        with col1:
                            st.write(f"**Name:** {result['Name']}")
                            st.write(f"**Email:** {result['Email']}")
                            st.write(f"**Phone:** {result['Phone']}")
                            st.write(f"**Match Score:** {result['Match_Percentage']}")
                            st.write(f"**Experience:** {result['Years_of_Experience']}")
                        
                        with col2:
                            st.write(f"**Education:** {result['Education']}")
                            st.write(f"**Companies:** {result['Companies_Worked']}")
                            st.write(f"**Skills Count:** {result['Matching_Skills_Count']}")
                        
                        st.write(f"**All Skills:** {result['Skills_Mentioned']}")
                        st.write(f"**Matching Skills:** {result['Skills_Matching_JD']}")
                
                # Export functionality (Enhanced)
                st.subheader("Export Results")
                
                col1, col2, col3 = st.columns(3)
                
                with col1:
                    excel_data = components['data_manager'].export_to_excel(results)
                    if excel_data:
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        st.download_button(
                            label="📊 Download Excel Report",
                            data=excel_data,
                            file_name=f"candidate_analysis_{timestamp}.xlsx",
                            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
                            use_container_width=True
                        )
        
        else:
            st.warning("⚠️ Please provide both job description and upload resume(s)")

# Tab 4: Interview (Same as original)
with tab4:
    st.header("Candidate Evaluation")
    
    # Check if we have processed candidates
    if 'processed_candidates' not in st.session_state or not st.session_state.processed_candidates:
        st.warning("⚠️ Please analyze resumes first in the 'JDs → Resumes Analysis' tab before starting interviews.")
    else:
        # Initialize interview state
        if 'interview_state' not in st.session_state:
            st.session_state.interview_state = 'setup'
            st.session_state.current_question = 0
            st.session_state.conversation_history = ""
            st.session_state.interview_questions = []
            st.session_state.interview_responses = []
        
        # Candidate selection
        # st.subheader("👤 Select Candidate")
        
        candidates = st.session_state.processed_candidates
        candidate_options = [f"{c['Name']} ({c['Filename']}) - Match: {c['Match_Percentage']}" for c in candidates]
        
        selected_idx = st.selectbox("Choose candidate:", range(len(candidate_options)),
                                   format_func=lambda x: candidate_options[x])
        
        selected_candidate = candidates[selected_idx]
        job_description = st.session_state.job_description
        
        # Display candidate summary
        with st.expander("📋 Candidate Summary", expanded=True):
            col1, col2 = st.columns(2)
            with col1:
                st.write(f"**Name:** {selected_candidate['Name']}")
                st.write(f"**Email:** {selected_candidate['Email']}")
                st.write(f"**Phone:** {selected_candidate['Phone']}")
                st.write(f"**Match Score:** {selected_candidate['Match_Percentage']}")
            with col2:
                st.write(f"**Experience:** {selected_candidate['Years_of_Experience']}")
                st.write(f"**Education:** {selected_candidate['Education']}")
                st.write(f"**Key Skills:** {selected_candidate['Skills_Matching_JD']}")
        
        # Interview Setup
        if st.session_state.interview_state == 'setup':
            st.subheader("Start Interview")

            st.checkbox("Enable Voice Response", value=False, help="Comming Soon")
            st.checkbox("Enable Video Interview", value=False, help="Comming Soon")

            if st.button("Begin Interview", type="primary", use_container_width=True):
                st.session_state.interview_state = 'active'
                st.session_state.current_candidate = selected_candidate
                st.session_state.current_question = 0
                st.session_state.conversation_history = ""
                st.session_state.interview_questions = []
                st.session_state.interview_responses = []
                st.rerun()
        
        # Active Interview
        elif st.session_state.interview_state == 'active':
            st.subheader(f"🎯 Interview in Progress - Question {st.session_state.current_question + 1}/5")
            
            # Progress bar
            progress = (st.session_state.current_question) / 5
            st.progress(progress)
            
            # Display conversation history
            if st.session_state.conversation_history:
                with st.expander("📝 Previous Questions & Answers"):
                    st.text_area("Conversation History:", st.session_state.conversation_history, height=200, disabled=True)
            
            # Generate and display current question
            if st.session_state.current_question < 5:
                # Generate question
                if st.session_state.current_question == 0:
                    # First question
                    with st.spinner("🤖 Generating first question..."):
                        current_question = components['interview_engine'].generate_first_question(
                            selected_candidate['Resume_Text'],
                            job_description,
                            selected_candidate,
                            selected_model
                        )
                else:
                    # Follow-up questions based on conversation
                    with st.spinner("🤖 Generating next question based on your responses..."):
                        current_question = components['interview_engine'].generate_next_question(
                            selected_candidate['Resume_Text'],
                            job_description,
                            selected_candidate,
                            st.session_state.conversation_history,
                            st.session_state.current_question,
                            selected_model
                        )
                
                # Display current question
                st.markdown("### 🤔 Interviewer:")
                st.info(f"**Question {st.session_state.current_question + 1}:** {current_question}")
                
                # Get candidate response
                st.markdown("### 💬 Your Response:")
                response = st.text_area(
                    "Please provide your answer:",
                    key=f"response_{st.session_state.current_question}",
                    height=150,
                    placeholder="Type your detailed response here..."
                )
                
                # Submit response button
                col1, col2 = st.columns([3, 1])
                with col2:
                    if st.button("Submit Answer", type="primary", disabled=not response.strip()):
                        # Store question and response
                        st.session_state.interview_questions.append(current_question)
                        st.session_state.interview_responses.append(response)
                        
                        # Update conversation history
                        st.session_state.conversation_history += f"\nQ{st.session_state.current_question + 1}: {current_question}\nA{st.session_state.current_question + 1}: {response}\n"
                        
                        # Move to next question
                        st.session_state.current_question += 1
                        
                        if st.session_state.current_question >= 5:
                            st.session_state.interview_state = 'completed'
                        
                        st.rerun()
            
            # Option to end interview early
            if st.session_state.current_question > 0:
                st.markdown("---")
                if st.button("🏁 End Interview Early", type="secondary"):
                    st.session_state.interview_state = 'completed'
                    st.rerun()
        
        # Interview Completed
        elif st.session_state.interview_state == 'completed':
            st.subheader("✅ Interview Completed!")
            st.success(f"Interview with {selected_candidate['Name']} has been completed successfully!")
            
            # Display final conversation
            with st.expander("📋 Complete Interview Transcript"):
                st.text_area("Full Conversation:", st.session_state.conversation_history, height=300, disabled=True)
            
            # Evaluate interview
            if st.button("📊 Get Final Evaluation & Hiring Decision", type="primary", use_container_width=True):
                with st.spinner("🤖 Evaluating interview performance and making hiring decision..."):
                    evaluation = components['interview_engine'].evaluate_final_interview(
                        st.session_state.conversation_history,
                        selected_candidate['Resume_Text'],
                        job_description,
                        selected_candidate,
                        selected_model
                    )
                    
                    st.subheader("📋 Final Interview Evaluation Report")
                    st.markdown(evaluation)
                    
                    # Create downloadable report
                    report_content = components['data_manager'].create_interview_report(
                        selected_candidate,
                        st.session_state.conversation_history,
                        evaluation
                    )
                    
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    st.download_button(
                        label="📄 Download Complete Interview Report",
                        data=report_content,
                        file_name=f"interview_report_{selected_candidate['Name'].replace(' ', '_')}_{timestamp}.txt",
                        mime="text/plain",
                        use_container_width=True
                    )
            
            # Reset interview
            st.markdown("---")
            if st.button("🔄 Start New Interview", type="secondary"):
                st.session_state.interview_state = 'setup'
                st.session_state.current_question = 0
                st.session_state.conversation_history = ""
                st.session_state.interview_questions = []
                st.session_state.interview_responses = []
                st.rerun()

# Tab 5: AI Assistant (Enhanced)
with tab5:
    st.header("AI Chat Assistant")
    st.write("Ask questions about candidates, job descriptions, career guidance, and hiring recommendations.")
    
    # Check available data
    has_candidates = 'processed_candidates' in st.session_state and st.session_state.processed_candidates
    has_reverse_matches = 'reverse_matches' in st.session_state and st.session_state.reverse_matches
    has_jds = len(components['jd_manager'].get_all_jds()) > 0
    
    if not (has_candidates or has_reverse_matches or has_jds):
        st.warning("⚠️ No data available for analysis. Please:")
        st.write("• Add job descriptions in the JD Management tab")
        st.write("• Analyze resumes in the Resume → JDs or JDs → Resumes tabs")
    else:
        # Data availability summary
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if has_jds:
                st.success(f"✅ {len(components['jd_manager'].get_all_jds())} JDs Available")
            else:
                st.info("ℹ️ No JDs Available")
        
        with col2:
            if has_candidates:
                st.success(f"✅ {len(st.session_state.processed_candidates)} Candidates Available")
            else:
                st.info("ℹ️ No Candidates Available")
        
        with col3:
            if has_reverse_matches:
                st.success(f"✅ {len(st.session_state.reverse_matches)} Job Matches Available")
            else:
                st.info("ℹ️ No Job Matches Available")
        
        # Initialize chat history
        if 'chat_history' not in st.session_state:
            st.session_state.chat_history = []
        
        # Chat mode selection
        # st.subheader("💭 Chat Mode")
        
        chat_modes = []
        if has_candidates:
            chat_modes.append("👥 Multi-Candidate Analysis")
        if has_reverse_matches:
            chat_modes.append("🎯 Career Guidance")
        if has_jds:
            chat_modes.append("📋 Job Description Analysis")
        
        if chat_modes:
            selected_chat_mode = st.radio("Choose chat focus:", chat_modes, horizontal=True)
        else:
            st.error("No data available for chat analysis")
            selected_chat_mode = None
        
        if selected_chat_mode:
            
            # Display chat history
            chat_container = st.container()
            with chat_container:
                for i, (question, answer) in enumerate(st.session_state.chat_history):
                    st.markdown(f"""
                    <div class="chat-message user-message">
                        <strong>You:</strong> {question}
                    </div>
                    """, unsafe_allow_html=True)
                    
                    st.markdown(f"""
                    <div class="chat-message ai-message">
                        <strong>AI Assistant:</strong> {answer}
                    </div>
                    """, unsafe_allow_html=True)
            
            # Chat input
            # col1, col2 = st.columns([4, 1])
            
            # with col1:
                if selected_chat_mode == "👥 Multi-Candidate Analysis":
                    placeholder = "e.g., Who is the best candidate? Compare top 3 candidates' skills. What are common skill gaps?"
                elif selected_chat_mode == "🎯 Career Guidance":
                    placeholder = "e.g., What career paths suit this candidate? Which skills should they develop? Salary expectations?"
                else:  # JD Analysis
                    placeholder = "e.g., Analyze job market trends. What skills are most in demand? Compare JD requirements."
                
                user_question = st.text_input(
                    "Ask your question:",
                    placeholder=placeholder,
                    key="chat_input"
                )
                send_button = st.button("send", type="primary", use_container_width=True)
                
            
                # Process chat input
                if send_button and user_question.strip():
                    with st.spinner("🤖 Analyzing data and generating response..."):
                        try:
                            if selected_chat_mode == "👥 Multi-Candidate Analysis" and has_candidates:
                                # Multi-candidate analysis
                                ai_response = components['interview_engine'].generate_multi_candidate_chat_response(
                                    user_question,
                                    st.session_state.processed_candidates,
                                    st.session_state.job_description,
                                    selected_model
                                )
                            
                            elif selected_chat_mode == "🎯 Career Guidance" and has_reverse_matches:
                                # Career guidance based on reverse matches
                                career_context = f"""
                                Based on the candidate's job matching analysis:
                                
                                Candidate: {st.session_state.current_resume_info['Name']}
                                Skills: {st.session_state.current_resume_info['Skills_Mentioned']}
                                Experience: {st.session_state.current_resume_info['Years_of_Experience']}
                                
                                Job Matches Summary:
                                """
                                
                                for i, match in enumerate(st.session_state.reverse_matches[:5], 1):
                                    career_context += f"\n{i}. {match['jd_title']} - {match['similarity_score']} match"
                                
                                career_context += f"\n\nUser Question: {user_question}"
                                
                                ai_response = components['llm_provider'].get_response(
                                    selected_model, 
                                    career_context,
                                    "You are a career counselor providing personalized guidance based on job market analysis."
                                )
                            
                            elif selected_chat_mode == "📋 Job Description Analysis" and has_jds:
                                # JD analysis
                                all_jds = components['jd_manager'].get_all_jds()
                                jd_context = f"""
                                Analyze the following job descriptions:
                                
                                """
                                
                                for jd in all_jds:
                                    jd_context += f"""
                                    JD: {jd['title']}
                                    Skills Required: {', '.join(jd['parsed_data']['skills_mentioned'])}
                                    Experience: {jd['parsed_data']['experience_required']}
                                    ---
                                    """
                                
                                jd_context += f"\n\nUser Question: {user_question}"
                                
                                ai_response = components['llm_provider'].get_response(
                                    selected_model,
                                    jd_context,
                                    "You are an HR analyst providing insights about job market trends and requirements."
                                )
                            
                            else:
                                ai_response = "I don't have the appropriate data to answer this question. Please ensure you have the relevant analysis completed first."
                            
                            # Add to chat history
                            st.session_state.chat_history.append((user_question, ai_response))
                            
                            # Clear input and rerun to show new message
                            st.rerun()
                            
                        except Exception as e:
                            st.error(f"Error generating response: {str(e)}")
                
                # Quick question buttons based on mode
                st.subheader("Quick Questions")
                
            if selected_chat_mode == "👥 Multi-Candidate Analysis":
                quick_questions = [
                    "Who is the best candidate for this role and why?",
                    "Compare the top 3 candidates' strengths and weaknesses",
                    "What skills are most commonly missing across all candidates?",
                    "Rank all candidates by their overall fit"
                ]
            elif selected_chat_mode == "🎯 Career Guidance":
                quick_questions = [
                    "What are the best career paths for this candidate?",
                    "Which skills should the candidate develop next?",
                    "Which job matches offer the best growth opportunities?",
                    "What certifications would benefit this candidate?"
                ]
            else:  # JD Analysis
                quick_questions = [
                    "What are the most in-demand skills across all JDs?",
                    "What are the common requirements across similar roles?",
                    "Which JDs are most competitive?",
                    "What trends do you see in job requirements?"
                ]
            
            cols = st.columns(2)
            for i, question in enumerate(quick_questions):
                with cols[i % 2]:
                    if st.button(question, key=f"quick_{i}"):
                        with st.spinner("🤖 Generating response..."):
                            try:
                                # Same logic as above for generating responses
                                if selected_chat_mode == "👥 Multi-Candidate Analysis" and has_candidates:
                                    ai_response = components['interview_engine'].generate_multi_candidate_chat_response(
                                        question,
                                        st.session_state.processed_candidates,
                                        st.session_state.job_description,
                                        selected_model
                                    )
                                elif selected_chat_mode == "🎯 Career Guidance" and has_reverse_matches:
                                    career_context = f"""
                                    Based on the candidate's job matching analysis:
                                    
                                    Candidate: {st.session_state.current_resume_info['Name']}
                                    Skills: {st.session_state.current_resume_info['Skills_Mentioned']}
                                    Experience: {st.session_state.current_resume_info['Years_of_Experience']}
                                    
                                    Job Matches Summary:
                                    """
                                    
                                    for i, match in enumerate(st.session_state.reverse_matches[:5], 1):
                                        career_context += f"\n{i}. {match['jd_title']} - {match['similarity_score']} match"
                                    
                                    career_context += f"\n\nUser Question: {question}"
                                    
                                    ai_response = components['llm_provider'].get_response(
                                        selected_model, 
                                        career_context,
                                        "You are a career counselor providing personalized guidance based on job market analysis."
                                    )
                                elif selected_chat_mode == "📋 Job Description Analysis" and has_jds:
                                    all_jds = components['jd_manager'].get_all_jds()
                                    jd_context = f"""
                                    Analyze the following job descriptions:
                                    
                                    """
                                    
                                    for jd in all_jds:
                                        jd_context += f"""
                                        JD: {jd['title']}
                                        Skills Required: {', '.join(jd['parsed_data']['skills_mentioned'])}
                                        Experience: {jd['parsed_data']['experience_required']}
                                        ---
                                        """
                                    
                                    jd_context += f"\n\nUser Question: {question}"
                                    
                                    ai_response = components['llm_provider'].get_response(
                                        selected_model,
                                        jd_context,
                                        "You are an HR analyst providing insights about job market trends and requirements."
                                    )
                                
                                st.session_state.chat_history.append((question, ai_response))
                                st.rerun()
                                
                            except Exception as e:
                                st.error(f"Error generating response: {str(e)}")
            
            # Clear chat history and export
            if st.session_state.chat_history:
                st.markdown("---")
                col1, col2 = st.columns(2)
                with col1:
                    if st.button(" Clear Chat History", type="secondary"):
                        st.session_state.chat_history = []
                        st.rerun()
                with col2:
                    if st.session_state.chat_history:
                        # Export chat history
                        chat_export = components['data_manager'].export_chat_history(st.session_state.chat_history)
                        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                        st.download_button(
                            label="📄 Export Chat History",
                            data=chat_export,
                            file_name=f"chat_history_{timestamp}.txt",
                            mime="text/plain"
                        )

# Footer
st.markdown("---")
st.markdown("""
<div style="text-align: center; color: #666; padding: 1rem;">
    <p><strong>TalentSync AI Enhanced</strong> - Complete JD-Resume Matching & Evaluation Platform</p>
    <p>Powered by Advanced AI Models | Built with Streamlit</p>
</div>
""", unsafe_allow_html=True)
