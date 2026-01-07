"""
Optimized Streamlit App for AI Test Automation - Integrated with FastAPI
- Uses FastAPI backend for all operations
- Supports single test case execution
- Real-time progress tracking via API polling
"""
import streamlit as st
import os
import json
import webbrowser
import time
import requests
from datetime import datetime
from dotenv import load_dotenv

# Page config
st.set_page_config(
    page_title="AI Test Automation Platform",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
        padding: 2rem;
        border-radius: 10px;
        text-align: center;
        color: white;
        margin-bottom: 2rem;
    }
    .status-box {
        padding: 1rem;
        border-radius: 8px;
        margin: 0.5rem 0;
    }
    .status-success { background-color: #d4edda; border-left: 4px solid #28a745; }
    .status-error { background-color: #f8d7da; border-left: 4px solid #dc3545; }
    .status-info { background-color: #d1ecf1; border-left: 4px solid #17a2b8; }
    .status-warning { background-color: #fff3cd; border-left: 4px solid #ffc107; }
</style>
""", unsafe_allow_html=True)

# Initialize session state
if 'test_history' not in st.session_state:
    st.session_state.test_history = []
if 'current_task_id' not in st.session_state:
    st.session_state.current_task_id = None

# API Configuration
API_BASE_URL = os.getenv("API_BASE_URL", "http://localhost:8000")
API_RUN_ENDPOINT = f"{API_BASE_URL}/api/tests/run"
API_STATUS_ENDPOINT = f"{API_BASE_URL}/api/tests/status"
API_RESULT_ENDPOINT = f"{API_BASE_URL}/api/tests"
API_REPORT_ENDPOINT = f"{API_BASE_URL}/api/tests"

# Header
st.markdown('''
<div class="main-header">
    <h1>AI-Powered Test Automation Platform</h1>
    <p>From Simple Prompts to Complex Testing Scenarios • Powered by FastAPI Backend</p>
</div>
''', unsafe_allow_html=True)

# Sidebar Configuration
with st.sidebar:
    st.header("⚙️ Configuration")
    
    # API Status Check
    try:
        health_response = requests.get(f"{API_BASE_URL}/health", timeout=2)
        if health_response.status_code == 200:
            st.success("✓ FastAPI Backend Connected")
        else:
            st.error("✗ FastAPI Backend Not Responding")
    except:
        st.error("✗ Cannot Connect to FastAPI Backend")
        st.info(f"Make sure API is running at: {API_BASE_URL}")
        st.info("Start it with: `python start_api.py`")
    
    st.divider()
    
    # AWS Credentials Check
    load_dotenv(override=True)
    aws_key = os.getenv("AWS_ACCESS_KEY_ID")
    aws_secret = os.getenv("AWS_SECRET_ACCESS_KEY")
    
    if aws_key and aws_secret:
        st.success("✓ AWS Credentials Loaded")
    else:
        st.error("✗ AWS Credentials Missing")
        st.info("Add to .env file:\n```\nAWS_ACCESS_KEY_ID=your_key\nAWS_SECRET_ACCESS_KEY=your_secret\nAWS_DEFAULT_REGION=us-east-1\n```")
    
    st.divider()
    
    # Website URL
    st.subheader("🌐 Target Website")
    website_url = st.text_input(
        "Website URL",
        value="https://www.w3schools.com",
        help="The website you want to test"
    )
    
    st.divider()
    
    # Browser Settings
    st.subheader("🖥️ Browser Settings")
    browser = st.selectbox(
        "Browser",
        ["chrome", "firefox", "edge"],
        help="Choose your browser"
    )
    
    headless = st.checkbox(
        "Headless Mode",
        value=False,
        help="Run browser in background (faster but no visual feedback)"
    )
    
    if not headless:
        st.info("💡 **Live Mode** - You'll see browser actions in real-time!")
    
    st.divider()
    
    # Statistics
    st.subheader("📊 Session Stats")
    total_tests = len(st.session_state.test_history)
    total_passed = sum(1 for t in st.session_state.test_history if t.get('status') == 'passed')
    total_failed = total_tests - total_passed
    
    col1, col2 = st.columns(2)
    with col1:
        st.metric("Tests Run", total_tests)
        st.metric("Passed", total_passed)
    with col2:
        st.metric("Failed", total_failed)
        pass_rate = (total_passed/total_tests*100) if total_tests > 0 else 0
        st.metric("Pass Rate", f"{pass_rate:.0f}%")

# Main Content Area
tab1, tab2, tab3, tab4 = st.tabs(["🧪 Run Tests", "📊 Results", "📋 History", "📚 Guide"])

# TAB 1: Run Tests
with tab1:
    st.header("🧪 Create and Run Tests")
    
    st.markdown("""
    **How it works:**
    1. Describe your test in natural language
    2. AI converts it to test automation code via FastAPI
    3. Tests execute via FastAPI backend
    4. Get detailed results and reports
    """)
    
    test_description = st.text_area(
        "📝 Describe Your Test",
        placeholder="""Examples:
        
Simple: Navigate to W3Schools and click Learn HTML

Medium: Navigate to W3Schools, click Learn HTML, then click HTML Introduction

Complex: Test the W3Schools tutorial navigation:
1. Navigate to the W3Schools homepage  
2. Click on the Learn HTML button
3. Click on HTML Introduction
4. Scroll down to view the content
5. Verify that HTML tutorial content is visible""",
        height=200,
        help="Describe what you want to test - can be as simple or complex as needed!"
    )
    
    col1, col2, col3 = st.columns([2, 1, 1])
    
    with col1:
        run_button = st.button(
            "🚀 Run Test",
            type="primary",
            use_container_width=True
        )
    
    with col2:
        clear_button = st.button(
            "🧹 Clear",
            use_container_width=True
        )
    
    with col3:
        if st.button("📊 View Swagger UI", use_container_width=True):
            webbrowser.open(f"{API_BASE_URL}/docs")
            st.success("Opening Swagger UI...")
    
    if clear_button:
        st.session_state.current_task_id = None
        st.rerun()
    
    if run_button:
        # Validation
        if not test_description.strip():
            st.error("⚠️ Please describe your test!")
            st.stop()
        
        if not website_url:
            st.error("⚠️ Please enter a website URL in the sidebar!")
            st.stop()
        
        if not aws_key or not aws_secret:
            st.error("⚠️ AWS credentials not configured!")
            st.stop()
        
        # Prepare API request
        payload = {
            "test_description": test_description,
            "website_url": website_url,
            "browser": browser,
            "headless": headless
        }
        
        # Execute test via API
        st.divider()
        st.markdown("### 🔄 Test Execution")
        
        progress_placeholder = st.empty()
        status_placeholder = st.empty()
        log_placeholder = st.empty()
        
        try:
            start_time = time.time()
            
            # Step 1: Start test execution
            status_placeholder.info("🚀 Starting test execution via FastAPI...")
            progress_placeholder.progress(0.1)
            
            try:
                response = requests.post(API_RUN_ENDPOINT, json=payload, timeout=10)
                response.raise_for_status()
                result = response.json()
                task_id = result.get('task_id')
                st.session_state.current_task_id = task_id
                
                log_placeholder.success(f"✓ Test started! Task ID: {task_id}")
                status_placeholder.info(f"📋 {result.get('message', 'Test execution started')}")
                
            except requests.exceptions.RequestException as e:
                st.error(f"❌ Failed to start test: {e}")
                if hasattr(e, 'response') and e.response is not None:
                    try:
                        error_detail = e.response.json()
                        st.error(f"Error details: {error_detail.get('detail', 'Unknown error')}")
                    except:
                        st.error(f"HTTP {e.response.status_code}: {e.response.text}")
                st.stop()
            
            # Step 2: Poll for status updates
            max_wait_time = 600  # 10 minutes max
            poll_interval = 2  # Poll every 2 seconds
            elapsed = 0
            
            while elapsed < max_wait_time:
                try:
                    status_response = requests.get(
                        f"{API_STATUS_ENDPOINT}/{task_id}",
                        timeout=5
                    )
                    status_response.raise_for_status()
                    status_data = status_response.json()
                    
                    current_status = status_data.get('status', 'unknown')
                    progress = status_data.get('progress', 0) / 100.0
                    message = status_data.get('message', '')
                    current_step = status_data.get('current_step', '')
                    
                    # Update UI
                    progress_placeholder.progress(progress)
                    status_placeholder.info(f"**{current_step}** - {message}")
                    
                    # Check if completed
                    if current_status in ['completed', 'failed', 'error']:
                        break
                    
                    time.sleep(poll_interval)
                    elapsed += poll_interval
                    
                except requests.exceptions.RequestException as e:
                    log_placeholder.warning(f"⚠️ Error polling status: {e}")
                    time.sleep(poll_interval)
                    elapsed += poll_interval
            
            # Step 3: Get final results
            progress_placeholder.progress(1.0)
            status_placeholder.info("📊 Fetching final results...")
            
            try:
                result_response = requests.get(
                    f"{API_RESULT_ENDPOINT}/{task_id}/result",
                    timeout=10
                )
                result_response.raise_for_status()
                final_result = result_response.json()
                
                # Display results
                st.divider()
                st.markdown("### 📊 Test Results Summary")
                
                status = final_result.get('status', 'unknown')
                execution_result = final_result.get('execution_result', {})
                screenshots = final_result.get('screenshots', [])
                
                col1, col2, col3, col4 = st.columns(4)
                
                with col1:
                    st.metric("Status", status.upper())
                with col2:
                    steps_gen = final_result.get('steps_generated', 0)
                    st.metric("Steps Generated", steps_gen)
                with col3:
                    screenshots_count = len(screenshots)
                    st.metric("Screenshots", screenshots_count)
                with col4:
                    elapsed_time = time.time() - start_time
                    st.metric("Duration", f"{elapsed_time:.1f}s")
                
                if status == 'completed':
                    return_code = execution_result.get('return_code', 1)
                    if return_code == 0:
                        st.success("🎉 **All tests passed!**")
                        st.balloons()
                    else:
                        st.warning("⚠️ **Some tests failed** - Check details below")
                elif status == 'failed':
                    st.error("❌ **Test execution failed**")
                    error_msg = final_result.get('error_message', 'Unknown error')
                    if error_msg:
                        st.error(f"Error: {error_msg}")
                else:
                    st.info(f"Status: {status}")
                
                # Show execution details
                with st.expander("📋 Execution Details"):
                    st.json(final_result)
                
                # Show screenshots if available
                if screenshots:
                    st.markdown("### 📸 Screenshots")
                    cols = st.columns(min(3, len(screenshots)))
                    for idx, screenshot_path in enumerate(screenshots[:9]):  # Show max 9
                        with cols[idx % 3]:
                            if os.path.exists(screenshot_path):
                                st.image(screenshot_path, caption=os.path.basename(screenshot_path))
                            else:
                                st.text(f"Not found: {screenshot_path}")
                
                # Report download
                report_path = final_result.get('report_path')
                if report_path and os.path.exists(report_path):
                    st.markdown("### 📄 Report")
                    with open(report_path, 'rb') as f:
                        st.download_button(
                            label="📥 Download HTML Report",
                            data=f.read(),
                            file_name=os.path.basename(report_path),
                            mime="text/html"
                        )
                    
                    # Auto-open report
                    if st.button("🔍 Open Report in Browser"):
                        webbrowser.open(f'file:///{os.path.abspath(report_path)}')
                
                # Save to history
                test_record = {
                    'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    'task_id': task_id,
                    'description': test_description[:100],
                    'url': website_url,
                    'browser': browser,
                    'status': status,
                    'duration': f"{elapsed_time:.1f}s",
                    'steps_generated': steps_gen,
                    'screenshots': len(screenshots)
                }
                st.session_state.test_history.insert(0, test_record)
                
            except requests.exceptions.RequestException as e:
                st.error(f"❌ Failed to fetch results: {e}")
                st.info(f"Task ID: {task_id}")
                st.info("You can check results in Swagger UI or use the API directly")
        
        except Exception as e:
            st.error(f"❌ Unexpected error: {e}")
            import traceback
            with st.expander("Error Details"):
                st.code(traceback.format_exc())

# TAB 2: Results
with tab2:
    st.header("📊 Test Results")
    
    if st.session_state.current_task_id:
        st.info(f"Current Task ID: `{st.session_state.current_task_id}`")
        
        if st.button("🔄 Refresh Results"):
            try:
                result_response = requests.get(
                    f"{API_RESULT_ENDPOINT}/{st.session_state.current_task_id}/result",
                    timeout=10
                )
                result_response.raise_for_status()
                final_result = result_response.json()
                st.json(final_result)
            except Exception as e:
                st.error(f"Error: {e}")
    else:
        st.info("No active test. Run a test from the 'Run Tests' tab.")

# TAB 3: History
with tab3:
    st.header("📋 Test History")
    
    if st.session_state.test_history:
        for idx, test in enumerate(st.session_state.test_history):
            with st.expander(f"{test['timestamp']} - {test['description']}"):
                col1, col2 = st.columns(2)
                with col1:
                    st.write(f"**Status:** {test.get('status', 'unknown')}")
                    st.write(f"**URL:** {test.get('url', 'N/A')}")
                    st.write(f"**Browser:** {test.get('browser', 'N/A')}")
                with col2:
                    st.write(f"**Duration:** {test.get('duration', 'N/A')}")
                    st.write(f"**Steps:** {test.get('steps_generated', 0)}")
                    st.write(f"**Screenshots:** {test.get('screenshots', 0)}")
                
                if test.get('task_id'):
                    st.code(f"Task ID: {test['task_id']}")
                    
                    # Button to view in Swagger UI
                    if st.button(f"View in Swagger UI", key=f"swagger_{idx}"):
                        webbrowser.open(f"{API_BASE_URL}/docs#/default/get_api_tests__task_id__result")
    else:
        st.info("No test history yet. Run your first test!")

# TAB 4: Guide
with tab4:
    st.header("📚 User Guide")
    
    st.markdown("""
    ## How to Use This Platform
    
    ### 1. Start the FastAPI Backend
    ```bash
    python start_api.py
    ```
    The API will start on `http://localhost:8000`
    
    ### 2. Run Tests
    - **Single Test:** Enter a test description and click "Run Test"
    
    ### 3. Monitor Progress
    - Progress bar shows real-time execution status
    - Status messages update automatically
    - Preview shows detected test cases before execution
    - Results appear when execution completes
    
    ### 4. View Results
    - Check the "Results" tab for detailed output
    - Download HTML reports
    - View screenshots captured during execution
    
    ### 5. Check Swagger UI
    - Click "View Swagger UI" button
    - Or visit: `http://localhost:8000/docs`
    - Test API endpoints directly using task_id
    
    ## API Integration
    This Streamlit UI uses the FastAPI backend for all operations:
    - `POST /api/tests/run` - Start test execution
    - `GET /api/tests/status/{task_id}` - Check progress
    - `GET /api/tests/{task_id}/result` - Get results
    - `GET /api/tests/{task_id}/report` - Download report
    
    """)

# Footer
st.divider()
st.markdown("""
<div style='text-align: center; color: #666; padding: 1rem;'>
    <p>AI-Powered Test Automation Platform • Built with Streamlit, FastAPI, AWS Bedrock, and Selenium</p>
    <p>From Simple Prompts to Complex Testing Scenarios</p>
</div>
""", unsafe_allow_html=True)
