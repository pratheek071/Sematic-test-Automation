"""
Custom HTML Report Generator
Generates G10X/TFG style execution reports with charts and detailed test results
"""
import json
import os
import re
from datetime import datetime
from pathlib import Path


class ReportGenerator:
    """Generate custom HTML reports from Behave test results"""
    
    def __init__(self):
        self.template_dir = "test_results/reports"
        os.makedirs(self.template_dir, exist_ok=True)
        
    def generate_report(self, behave_json_path: str, output_path: str = None) -> str:
        """Generate HTML report from Behave JSON output"""
        
        # Read Behave JSON results
        if not os.path.exists(behave_json_path):
            return None
            
        with open(behave_json_path, 'r', encoding='utf-8') as f:
            results = json.load(f)
        
        # Load screenshot metadata if available
        screenshot_metadata = self._load_screenshot_metadata()
        
        # Parse results
        report_data = self._parse_results(results, screenshot_metadata)
        
        # Generate HTML
        html_content = self._generate_html(report_data)
        
        # Save report
        if output_path is None:
            timestamp = datetime.now().strftime("%Y%m%d%H%M%S")
            output_path = f"{self.template_dir}/ExecutionReport_{timestamp}.html"
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(html_content)
        
        return output_path
    
    def _get_feature_content(self, feature_name: str) -> str:
        """Get the content of the feature file"""
        try:
            # Convert feature name to filename
            feature_filename = feature_name.lower().replace(' ', '_') + '.feature'
            feature_path = f"features/{feature_filename}"
            
            if os.path.exists(feature_path):
                with open(feature_path, 'r', encoding='utf-8') as f:
                    return f.read()
            else:
                # Try to find any feature file
                import glob
                feature_files = glob.glob("features/*.feature")
                if feature_files:
                    # Use the most recent one
                    latest_feature = max(feature_files, key=os.path.getmtime)
                    with open(latest_feature, 'r', encoding='utf-8') as f:
                        return f.read()
                return "Feature file not found"
        except Exception as e:
            return f"Error reading feature file: {e}"
    
    def _load_screenshot_metadata(self) -> dict:
        """Load screenshot metadata from test results"""
        try:
            # Find latest screenshot metadata file
            import glob
            metadata_files = glob.glob("test_results/screenshot_metadata_*.json")
            if metadata_files:
                latest_metadata = max(metadata_files, key=os.path.getmtime)
                print(f"[IMG] Loading screenshot metadata from: {latest_metadata}")
                with open(latest_metadata, 'r', encoding='utf-8') as f:
                    metadata = json.load(f)
                    # metadata is already a dict with keys like:
                    # "scenario_name_screenshots" -> list of screenshot objects
                    # "scenario_name_step_text" -> screenshot path
                    print(f"[IMG] Loaded {len(metadata)} screenshot metadata entries")
                    return metadata
        except Exception as e:
            print(f"[WARNING] Could not load screenshot metadata: {e}")
            import traceback
            traceback.print_exc()
        return {}
    
    def _parse_results(self, results: list, screenshot_metadata: dict = None) -> dict:
        """Parse Behave JSON results into report data structure"""
        
        if screenshot_metadata is None:
            screenshot_metadata = {}
        
        total_passed = 0
        total_failed = 0
        total_skipped = 0
        
        suites = []
        
        for feature in results:
            feature_name = feature.get('name', 'Unknown Feature')
            feature_id = feature_name.replace(' ', '_')
            
            scenarios = []
            
            for element in feature.get('elements', []):
                if element.get('type') == 'scenario':
                    scenario_name = element.get('name', 'Unknown Scenario')
                    # OPTIMIZED: Better scenario ID generation (handle special chars, ensure uniqueness)
                    scenario_name_clean = re.sub(r'[^a-zA-Z0-9_]', '_', scenario_name)[:50]
                    scenario_id = f"{feature_id}_{scenario_name_clean}_{len(scenarios)}"
                    
                    status = element.get('status', 'unknown')
                    tags = [tag.replace('@', '') for tag in element.get('tags', [])]
                    
                    steps = []
                    scenario_duration = 0
                    
                    for step in element.get('steps', []):
                        # Behave includes trailing space in keyword: "Given ", "When ", etc.
                        step_keyword_raw = step.get('keyword', '')
                        step_keyword = step_keyword_raw.strip()  # Remove trailing space for display
                        step_name = step.get('name', '')
                        step_result = step.get('result', {})
                        step_status = step_result.get('status', 'unknown')
                        step_duration = step_result.get('duration', 0)
                        
                        scenario_duration += step_duration
                        
                        # OPTIMIZED: Get screenshot for this step with better matching
                        # Metadata structure: {"Scenario Name": [{"step": "Given step text", "filepath": "...", ...}, ...]}
                        screenshot_path = None
                        step_full_text = f"{step_keyword} {step_name}"
                        
                        # Look for screenshot in scenario's screenshot list (exact match first)
                        if scenario_name in screenshot_metadata:
                            scenario_screenshot_list = screenshot_metadata[scenario_name]
                            if isinstance(scenario_screenshot_list, list):
                                # Try exact match first
                                for ss_info in scenario_screenshot_list:
                                    if isinstance(ss_info, dict):
                                        ss_step = ss_info.get('step', '')
                                        if ss_step == step_full_text:
                                            screenshot_path = ss_info.get('filepath', None)
                                            break
                                # If no exact match, try partial match (step name only)
                                if not screenshot_path:
                                    step_name_only = step_name.strip()
                                    for ss_info in scenario_screenshot_list:
                                        if isinstance(ss_info, dict):
                                            ss_step = ss_info.get('step', '')
                                            if step_name_only in ss_step or ss_step.endswith(step_name_only):
                                                screenshot_path = ss_info.get('filepath', None)
                                                break
                        
                        # Get error message if step failed
                        error_message = None
                        if step_status == 'failed':
                            error_message = step_result.get('error_message', None)
                            # Also check in screenshot metadata
                            if scenario_name in screenshot_metadata:
                                scenario_screenshot_list = screenshot_metadata[scenario_name]
                                if isinstance(scenario_screenshot_list, list):
                                    for ss_info in scenario_screenshot_list:
                                        if isinstance(ss_info, dict) and ss_info.get('step') == step_full_text and ss_info.get('error'):
                                            error_message = ss_info.get('error')
                                            break
                        
                        steps.append({
                            'keyword': step_keyword,
                            'name': step_name,
                            'status': step_status,
                            'duration': step_duration,
                            'screenshot': screenshot_path,
                            'error': error_message
                        })
                    
                    # Convert duration from seconds to milliseconds
                    scenario_duration_ms = int(scenario_duration * 1000)
                    
                    # Get all screenshots for this scenario
                    # Metadata structure: {"Scenario Name": [{"step": "...", "filepath": "...", ...}, ...]}
                    scenario_screenshots = screenshot_metadata.get(scenario_name, [])
                    if not isinstance(scenario_screenshots, list):
                        scenario_screenshots = []
                    print(f"[IMG] Scenario '{scenario_name}': Found {len(scenario_screenshots)} screenshots")
                    if not scenario_screenshots:
                        print(f"   [WARNING] Screenshot key '{scenario_name}' not in metadata")
                        print(f"   Available keys: {list(screenshot_metadata.keys())}")
                    
                    scenarios.append({
                        'id': scenario_id,
                        'name': scenario_name,
                        'status': status,
                        'tags': tags,
                        'duration': scenario_duration_ms,
                        'steps': steps,
                        'screenshots': scenario_screenshots
                    })
                    
                    if status == 'passed':
                        total_passed += 1
                    elif status == 'failed':
                        total_failed += 1
                    elif status == 'skipped':
                        total_skipped += 1
            
            if scenarios:
                suites.append({
                    'id': feature_id,
                    'name': feature_name,
                    'scenarios': scenarios,
                    'browser': 'chrome'  # Default, can be extracted from tags
                })
        
        return {
            'passed': total_passed,
            'failed': total_failed,
            'skipped': total_skipped,
            'suites': suites,
            'timestamp': datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        }
    
    def _generate_html(self, data: dict) -> str:
        """Generate complete HTML report"""
        
        # Generate suite navigation items
        suite_nav_html = ""
        for suite in data['suites']:
            suite_nav_html += f'''<li onclick="ShowMainSection('{suite['id']}')">
 <i class="fa fa-list" aria-hidden="true" #></i>
 <a>{suite['name']}</a>
 </li>\n'''
        
        # Generate dashboard journey table rows
        journey_table_html = ""
        for idx, suite in enumerate(data['suites'], 1):
            status_icon = '<i class="fa fa-check passicon extralarge"></i>' if all(
                s['status'] == 'passed' for s in suite['scenarios']
            ) else '<i class="fa fa-times failicon extralarge"></i>'
            
            journey_table_html += f'''<tr>
<td class="serial">{idx}.</td>
<td class="journeyname"><span  onclick="ShowMainSection('{suite['id']}')">{suite['name']}</span></td>
<td><span>{status_icon}</span></td>
<td><span></span></td>
<td><span></span></td>
<td><span></span> </td>
<td><span></span> </td>
</tr>\n'''
        
        # Generate suite detail sections
        suite_sections_html = ""
        for suite in data['suites']:
            suite_sections_html += self._generate_suite_section(suite)
        
        # Generate chart data
        chart_data = {
            'passed': data['passed'],
            'failed': data['failed'],
            'skipped': data['skipped'],
            'suites': data['suites']
        }
        
        # Complete HTML
        html = f'''<!doctype html>
<!--[if lt IE 7]>      <html class="no-js lt-ie9 lt-ie8 lt-ie7" lang=""> <![endif]-->
<!--[if IE 7]>         <html class="no-js lt-ie9 lt-ie8" lang=""> <![endif]-->
<!--[if IE 8]>         <html class="no-js lt-ie9" lang=""> <![endif]-->
<!--[if gt IE 8]><!-->
<html class="no-js" lang="" dir="ltr">

<head>
    <meta charset="utf-8">
    <meta http-equiv="X-UA-Compatible" content="IE=edge">
    <title>Test Execution Report - CrewAI BDD</title>
    <meta name="description" content="AI-Generated Test Execution Report">
    <meta name="viewport" content="width=device-width, initial-scale=1">

    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/bootstrap@4.1.3/dist/css/bootstrap.min.css">
    <link rel="stylesheet" href="https://cdn.jsdelivr.net/npm/font-awesome@4.7.0/css/font-awesome.min.css">
    <script src="https://cdn.jsdelivr.net/npm/apexcharts"></script>
    
    <style>
        {self._get_css_styles()}
    </style>
</head>

<body>
    <div id="content">
        <div class="app">
            <div class="app__nav">
                <div class="side-nav">
                    <div class="side-nav__head">
                        <h3 style="color: white; text-align: center; padding: 20px;">🤖 AI-Powered BDD</h3>
                    </div>
                    <div class="side-nav__head">
                        Test Automation Report
                    </div>

                    <nav class="navbar">
                        <div id="main-menu" class="main-menu">
                            <ul class="nav navbar-nav">
                                <li class="active mainitem" onclick="ShowMainSection('dash')">
                                    <a><i class="menu-icon fa fa-laptop"></i>Dashboard </a>
                                </li>
                                <li class="menu-title mainitem">Execution Details</li>
                                <li class="menu-item-has-children dropdown">
                                    <a class="dropdown-toggle collapsible mainitem"> <i
                                            class="menu-icon fa fa-cogs"></i>Suites</a>
                                    <ul class="sub-menu children dropdown-menu">
                                       {suite_nav_html}
                                    </ul>
                                </li>
                            </ul>
                        </div>
                    </nav>
                </div>
            </div>

            <div class="app__content mainsection" id="dash">
                <div class="side-by-side">
                    <div id="dashboard" class="content" style="display: block;">
                        <div class="animated fadeIn">
                            <div class="row justify-content-center">
                                <div class="col-lg-3 col-md-6">
                                    <div class="card">
                                        <div class="card-body">
                                            <div class="stat-widget-five">
                                                <div class="stat-icon dib passicon">
                                                    <i class="fa fa-check"></i>
                                                </div>
                                                <div class="stat-content">
                                                    <div class="text-left dib">
                                                        <div class="stat-text"><span class="count">{data['passed']}</span></div>
                                                        <div class="stat-heading">Passed</div>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <div class="col-lg-3 col-md-6">
                                    <div class="card">
                                        <div class="card-body">
                                            <div class="stat-widget-five">
                                                <div class="stat-icon dib failicon">
                                                    <i class="fa fa-times"></i>
                                                </div>
                                                <div class="stat-content">
                                                    <div class="text-left dib">
                                                        <div class="stat-text"><span class="count">{data['failed']}</span></div>
                                                        <div class="stat-heading">Failed</div>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>

                                <div class="col-lg-3 col-md-6">
                                    <div class="card">
                                        <div class="card-body">
                                            <div class="stat-widget-five">
                                                <div class="stat-icon dib skipicon">
                                                    <i class="fa fa-ban" aria-hidden="true"></i>
                                                </div>
                                                <div class="stat-content">
                                                    <div class="text-left dib">
                                                        <div class="stat-text"><span class="count">{data['skipped']}</span></div>
                                                        <div class="stat-heading">Skipped</div>
                                                    </div>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                            <div class="row justify-content-center">
                                <div class="col-lg-6 col-md-6">
                                    <div class="card">
                                        <div class="card-body">
                                            <div id="piechart"></div>
                                        </div>
                                    </div>
                                </div>
                                <div class="col-lg-6 col-md-6">
                                    <div class="card">
                                        <div class="card-body">
                                            <div id="barchart"></div>
                                        </div>
                                    </div>
                                </div>
                            </div>

                            <div class="row justify-content-center journeytable">
                                <div class="status">
                                    <div class="row justify-content-center">
                                        <div class="card">
                                            <div class="card-body box-title">
                                                <h4>Execution Details</h4>
                                            </div>
                                            <div class="card-body--">
                                                <div class="table-stats status-table ov-h">
                                                    <table class="table">
                                                        <thead>
                                                            <tr class="tableheadertop">
                                                                <th class="tableheader" style="width: 5%" colspan="1">#</th>
                                                                <th class="tableheader" style="width: 5%;" colspan="1">Test Suite</th>
                                                                <th class="tableheader" style="width: 5%" colspan="3">Browsers</th>
                                                                <th class="tableheader" style="width: 3%;text-align: center;" colspan="2">Devices</th>
                                                            </tr>
                                                            <tr class="tableheaderbottom">
                                                                <th class="tableheader"></th>
                                                                <th class="tableheader"></th>
                                                                <th class="tableheader">Chrome</th>
                                                                <th class="tableheader">Edge</th>
                                                                <th class="tableheader">Firefox</th>
                                                                <th class="tableheader">Android</th>
                                                                <th class="tableheader">IOS</th>
                                                            </tr>
                                                        </thead>
                                                        <tbody>
                                                           {journey_table_html}
                                                        </tbody>
                                                    </table>
                                                </div>
                                            </div>
                                        </div>
                                    </div>
                                </div>
                            </div>
                        </div>
                    </div>
                </div>
            </div>
            
            {suite_sections_html}
            
        </div>
    </div>

    <!-- Scripts -->
    <script src="https://cdn.jsdelivr.net/npm/jquery@2.2.4/dist/jquery.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/popper.js@1.14.4/dist/umd/popper.min.js"></script>
    <script src="https://cdn.jsdelivr.net/npm/bootstrap@4.1.3/dist/js/bootstrap.min.js"></script>

    {self._generate_javascript(chart_data)}

</body>
</html>'''
        
        return html
    
    def _generate_suite_section(self, suite: dict) -> str:
        """Generate HTML for a single test suite section"""
        
        # Generate scenario list
        scenario_list_html = ""
        for idx, scenario in enumerate(suite['scenarios'], 1):
            status_class = 'fa-check-circle' if scenario['status'] == 'passed' else 'fa-times-circle'
            status_color = '' if scenario['status'] == 'passed' else 'style="color: red;"'
            active_class = ' active' if idx == 1 else ''
            
            scenario_list_html += f'''<li class="node node__leaf{active_class} {suite['id']}_{scenario['id']}" style="cursor: pointer;">
                                        <div class="node__title">
                                            <div class="node__anchor">
                                                 <span class="fa fa-fw {status_class}" {status_color}></span>
                                            </div>
                                            <div class="node__order">#{idx}</div>
                                            <div class="node__name">{scenario['name']}</div>
                                            <div class="tree__strut">&nbsp;</div>
                                            <div class="node__stats">{scenario['duration']}</div></div>
                                    </li>\n'''
        
        # Generate scenario detail sections
        scenario_details_html = ""
        for idx, scenario in enumerate(suite['scenarios']):
            # Make first scenario visible by default
            is_first = (idx == 0)
            scenario_details_html += self._generate_scenario_detail(suite, scenario, is_first)
        
        suite_status_icon = '<i class="fa fa-check"></i>' if all(
            s['status'] == 'passed' for s in suite['scenarios']
        ) else '<i class="fa fa-times"></i>'
        
        suite_status_class = 'passicon' if all(
            s['status'] == 'passed' for s in suite['scenarios']
        ) else 'failicon'
        
        return f'''<div class="app__content mainsection" id="{suite['id']}" style="display: none;">
    <div class="side-by-side">
        <div class="side-by-side__left" style="width: calc(49.8677% - 3.5px);">
            <div class="journeylist">
                <h2 class="leftheading">Suites - <em>{suite['name']}</em></h2>
                  <div class="chrome">
                                <button class="collapsible journeytitle"><i class="journeyarrow"></i>
                                    {suite['name']} - {suite['browser']}
                                      <div class="stat-icon dib {suite_status_class}">
                                        {suite_status_icon}
                                    </div>                                </button>

                                <ul class="node__children">
                                     {scenario_list_html}
                                </ul>
                            </div>
            </div>

        </div>
        <div class="gutter gutter-horizontal"></div>
        <div class="side-by-side__right" style="width: calc(50.1323% - 3.5px);">
            <div class="journeydetails">
                <div class="{suite['id']}">
                        {scenario_details_html}
                </div>
            </div>
        </div>
    </div>
</div>'''
    
    def _generate_scenario_detail(self, suite: dict, scenario: dict, is_first: bool = False) -> str:
        """Generate HTML for scenario detail view"""
        
        status_label = scenario['status'].upper()
        status_class = f"status_{status_label}"
        
        # Generate steps HTML
        steps_html = ""
        for step in scenario['steps']:
            step_status_class = step['status']
            screenshot_html = ""
            
            # Check if screenshot exists for this step
            if step.get('screenshot'):
                screenshot_path = step['screenshot']
                # Convert absolute path to relative path for HTML
                if os.path.exists(screenshot_path):
                    # Get relative path from report directory and convert to forward slashes for HTML
                    rel_path = os.path.relpath(screenshot_path, 'test_results/reports').replace('\\', '/')
                    screenshot_html = f'''<li><span class="caret screenshot">[IMG] Screenshot</span>
            <ul class="nested">
                <a class="downloadimg" href="{rel_path}" target="_blank" download>
                    <img src="{rel_path}" width="400" height="250" style="border:2px solid #ddd; border-radius:5px;"><br>
                    <small>Click to view full size</small>
                </a>
            </ul>
        </li>'''
                else:
                    screenshot_html = '<li><span style="color:#999;">📷 Screenshot not available</span></li>'
            else:
                screenshot_html = '<li><span style="color:#999;">📷 Screenshot not captured</span></li>'
            
            # Generate error message HTML for ALL steps (show error or "No errors")
            if step_status_class == "failed" and step.get('error'):
                # Step failed - show error details in red
                error_html = f'''<li><span class="caret" style="color:#dc3545">[X] Error</span>
            <ul class="nested">
                <div style="background:#f8d7da; padding:10px; border-left:3px solid #dc3545; margin:5px 0; border-radius:4px;">
                    <p style="margin:0; font-size:12px; color:#721c24;"><strong>Error:</strong></p>
                    <pre style="margin-top:5px; color:#721c24; font-size:11px; white-space:pre-wrap;">{step.get('error', 'Unknown error')}</pre>
                </div>
            </ul>
        </li>'''
            else:
                # Step passed - show "No errors" in green (collapsible but empty)
                error_html = f'''<li><span class="caret" style="color:#28a745">✓ Error</span>
            <ul class="nested">
                <div style="background:#d4edda; padding:10px; border-left:3px solid #28a745; margin:5px 0; border-radius:4px;">
                    <p style="margin:0; font-size:12px; color:#155724;"><strong>No errors</strong></p>
                </div>
            </ul>
        </li>'''
            
            steps_html += f'''<li class="{step_status_class}">
   <span class="caret"> {step['keyword']} {step['name']}</span>
    <ul class="nested">
        {screenshot_html}
        {error_html}
        <li><span class="caret healing" style="color:#4CAF50">🤖 AI-Generated</span>
            <ul class="nested">
                <div style="background:#E8F5E9; padding:10px; border-left:3px solid #4CAF50; margin:5px 0;">
                    <p style="margin:0; font-size:12px;"><strong>AI Generation:</strong></p>
                    <div style="margin-top:5px;"><span style='color:green'>[OK] Step definition generated by AI based on natural language</span></div>
                </div>
            </ul>
        </li>
    </ul>
</li>'''
        
        tags_html = ' '.join([f'<span class="label label__info">["@{tag}"]</span>' for tag in scenario['tags']])
        
        # Generate screenshot gallery HTML
        screenshot_gallery_html = ""
        scenario_screenshots = scenario.get('screenshots', [])
        if scenario_screenshots:
            gallery_items = ""
            for idx, screenshot_info in enumerate(scenario_screenshots, 1):
                screenshot_path = screenshot_info.get('path', '')
                if os.path.exists(screenshot_path):
                    # Convert to relative path and use forward slashes for HTML URLs
                    rel_path = os.path.relpath(screenshot_path, 'test_results/reports').replace('\\', '/')
                    status_badge = screenshot_info.get('status', 'PASSED')
                    badge_color = '#00B978' if status_badge == 'PASSED' else '#FF6961'
                    gallery_items += f'''
                    <div style="display:inline-block; margin:10px; text-align:center;">
                        <div style="background:{badge_color}; color:white; padding:3px 8px; border-radius:3px; font-size:10px; margin-bottom:5px;">
                            {status_badge}
                        </div>
                        <a href="{rel_path}" target="_blank">
                            <img src="{rel_path}" width="180" height="120" style="border:2px solid #ddd; border-radius:5px; cursor:pointer;" 
                                 title="{screenshot_info.get('step', 'Screenshot')}">
                        </a>
                        <div style="font-size:10px; color:#666; margin-top:5px;">Step {idx}</div>
                    </div>'''
            
            screenshot_gallery_html = f'''
                <div class="pane__section">
                    <h3 class="result_section-title">[SCREENSHOTS] ({len(scenario_screenshots)})</h3>
                    <div style="background:#f8f9fa; padding:15px; border-radius:8px; max-height:400px; overflow-y:auto;">
                        {gallery_items}
                    </div>
                </div>'''
        
        display_style = "block" if is_first else "none"
        return f'''<div id="{suite['id']}_{scenario['id']}" class="TCID" style="display: {display_style};">
        <div class="subtitle long-line line-ellipsis">
            <span> {suite['name']} - {suite['browser']}: {scenario['name']}</span>
        </div>
        <h2 class="pane_title">
            <div class="test-result_status">
                <span class="status_label {status_class}">{status_label}</span>
            </div>
            <div class="test-result_name">
                <span class="long-line">{scenario['name']}</span>
            </div>
        </h2>

        <div class="test-result_content">
            <div class="pane_section">
                <div class="test-result-overview__tags"><br>
                    {tags_html}<span style="margin-right:2px;background:transparent"></span></div>
                    <div class="pane__section"></div>
                    <div class="pane__section">🤖 AI-Generated Test</div>
                    <div class="pane__section"> <span>
                            Duration:
                            <span class="fa fa-clock-o"></span>
                            {scenario['duration']} ms
                        </span>
                    </div>
                </div>

                <div class="pane__section">
                    <h3 class="result_section-title">Description</h3>
                    <div class="description__text">
                        AI-generated test scenario with dynamic step definitions
                    </div>
                </div>
                
                <div class="pane__section">
                    <h3 class="result_section-title">[FEATURE] Feature File</h3>
                    <button class="collapsible journeytitle" style="width:100%; background:#34495e; color:white;">
                        <i class="journeyarrow"></i> View Generated Feature
                    </button>
                    <div style="display:none; padding:10px;">
                        <pre style="background:#f8f9fa; padding:15px; border-radius:5px; border:1px solid #ddd; max-height:400px; overflow-y:auto; font-size:12px; color:#333;">{self._get_feature_content(suite['name'])}</pre>
                    </div>
                </div>
                
                {screenshot_gallery_html}
                
                <div class="pane__section">
                    <h3 class="result_section-title">Execution</h3>
                    <div class="panel-heading collapsed" data-toggle="collapse"
                        data-target="#bar_{scenario['id']}">
                        <i class="fa fa-fw fa-chevron-down"></i>
                        <i class="fa fa-fw fa-chevron-right"></i>Test Body
                    </div>
                    <div class="panel-body collapse show" id="bar_{scenario['id']}">
                        <ul id="stepsUL">
                               {steps_html}
                        </ul>
                    </div>
                </div>
            </div>
        </div>
'''
    
    def _get_css_styles(self) -> str:
        """Return embedded CSS styles"""
        return '''
        body { font-family: 'Segoe UI', Tahoma, Geneva, Verdana, sans-serif; background: #f5f5f5; margin: 0; padding: 0; }
        .app { display: flex; height: 100vh; }
        .app__nav { width: 250px; background: #2c3e50; color: white; overflow-y: auto; }
        .side-nav { padding: 20px 0; }
        .side-nav__head { padding: 10px 20px; border-bottom: 1px solid #34495e; }
        .navbar { padding: 0; }
        .main-menu { padding: 0; }
        .nav { flex-direction: column; }
        .nav li { list-style: none; padding: 12px 20px; cursor: pointer; transition: background 0.3s; }
        .nav li:hover { background: #34495e; }
        .nav li.active { background: #3498db; }
        .menu-icon { margin-right: 10px; }
        .menu-title { font-weight: bold; color: #95a5a6; padding: 20px 20px 10px; }
        .dropdown-menu { display: none; padding-left: 20px; }
        .collapsible.active + .dropdown-menu { display: block; }
        .app__content { flex: 1; overflow-y: auto; padding: 30px; }
        .mainsection { display: none; }
        .card { background: white; border-radius: 8px; box-shadow: 0 2px 4px rgba(0,0,0,0.1); margin-bottom: 20px; }
        .card-body { padding: 20px; }
        .stat-widget-five { display: flex; align-items: center; }
        .stat-icon { width: 60px; height: 60px; border-radius: 50%; display: flex; align-items: center; justify-content: center; margin-right: 20px; }
        .passicon { background: #00B978; color: white; }
        .failicon { background: #FF6961; color: white; }
        .skipicon { background: #DDDDDD; color: white; }
        .stat-text { font-size: 32px; font-weight: bold; }
        .stat-heading { font-size: 14px; color: #7f8c8d; }
        .table { width: 100%; margin: 0; }
        .table th { background: #ecf0f1; padding: 12px; text-align: left; }
        .table td { padding: 12px; border-bottom: 1px solid #ecf0f1; }
        .journeyname { color: #3498db; cursor: pointer; }
        .journeyname:hover { text-decoration: underline; }
        .side-by-side { display: flex; gap: 10px; height: 100%; }
        .side-by-side__left, .side-by-side__right { background: white; border-radius: 8px; padding: 20px; overflow-y: auto; }
        .collapsible { background: #3498db; color: white; cursor: pointer; padding: 15px; width: 100%; border: none; text-align: left; outline: none; font-size: 16px; border-radius: 5px; margin-bottom: 10px; }
        .collapsible:hover { background: #2980b9; }
        .node__children { list-style: none; padding: 0; margin: 10px 0; }
        .node__leaf { padding: 10px; border-left: 3px solid #3498db; margin: 5px 0; cursor: pointer; transition: background 0.3s; }
        .node__leaf:hover { background: #ecf0f1; }
        .node__leaf.active { background: #3498db; color: white; }
        .node__title { display: flex; align-items: center; gap: 10px; }
        .node__order { font-weight: bold; }
        .node__name { flex: 1; }
        .node__stats { color: #7f8c8d; font-size: 12px; }
        .TCID { padding: 20px; }
        .pane_title { display: flex; gap: 15px; align-items: center; margin: 20px 0; }
        .status_label { padding: 5px 15px; border-radius: 20px; font-size: 12px; font-weight: bold; }
        .status_PASSED { background: #00B978; color: white; }
        .status_FAILED { background: #FF6961; color: white; }
        .status_SKIPPED { background: #DDDDDD; color: white; }
        .panel-heading { background: #ecf0f1; padding: 12px; cursor: pointer; margin: 10px 0; border-radius: 5px; }
        .panel-heading:hover { background: #d5dbdb; }
        .panel-body { padding: 15px; background: #f8f9fa; border-radius: 5px; }
        #stepsUL { list-style: none; padding: 0; }
        #stepsUL li { margin: 10px 0; padding: 10px; border-left: 3px solid #95a5a6; }
        #stepsUL li.passed { border-left-color: #00B978; background: #E8F5E9; }
        #stepsUL li.failed { border-left-color: #FF6961; background: #FFEBEE; }
        .caret { cursor: pointer; font-weight: bold; }
        .caret::before { content: "▶ "; display: inline-block; margin-right: 6px; }
        .caret-down::before { transform: rotate(90deg); }
        .nested { display: none; padding-left: 20px; margin-top: 10px; }
        .nested.active { display: block; }
        .label__info { background: #3498db; color: white; padding: 3px 10px; border-radius: 3px; margin: 2px; display: inline-block; font-size: 11px; }
        .extralarge { font-size: 24px; }
        '''
    
    def _generate_javascript(self, data: dict) -> str:
        """Generate JavaScript for charts and interactions"""
        
        suite_names = [suite['name'].upper() for suite in data['suites']]
        chrome_durations = [sum(s['duration'] for s in suite['scenarios']) / 1000 for suite in data['suites']]
        
        return f'''
    <script>
        function ShowMainSection(Divname) {{
            var coll = document.getElementsByClassName("mainsection");
            for (var i = 0; i < coll.length; i++) {{
                coll[i].style.display = 'none';
            }}
            document.getElementById(Divname).style.display = "block";
        }}

        // Collapsible
        var coll = document.getElementsByClassName("collapsible");
        for (var i = 0; i < coll.length; i++) {{
            coll[i].addEventListener("click", function() {{
                this.classList.toggle("active");
                var details = this.nextElementSibling;
                details.style.display = details.style.display === "block" ? "none" : "block";
            }});
        }}

        // Node leaf
        var leaves = document.getElementsByClassName("node__leaf");
        for (var i = 0; i < leaves.length; i++) {{
            leaves[i].addEventListener("click", function() {{
                var actives = document.querySelectorAll(".node__leaf.active");
                actives.forEach(el => el.classList.remove("active"));
                this.classList.add("active");
                
                var tcids = document.getElementsByClassName("TCID");
                for (var j = 0; j < tcids.length; j++) {{
                    tcids[j].style.display = "none";
                }}
                
                var className = this.classList[this.classList.length - 1];
                var el = document.getElementById(className);
                if (el) el.style.display = "block";
            }});
        }}

        // Caret
        var carets = document.getElementsByClassName("caret");
        for (var i = 0; i < carets.length; i++) {{
            carets[i].addEventListener("click", function() {{
                this.parentElement.querySelector(".nested").classList.toggle("active");
                this.classList.toggle("caret-down");
            }});
        }}

        // Pie Chart
        var pieOptions = {{
            series: [{data['skipped']}, {data['failed']}, {data['passed']}],
            labels: ["Skipped", "Failed", "Passed"],
            chart: {{ type: 'donut', height: 250 }},
            colors: ["#DDDDDD", "#FF6961", "#00B978"],
            title: {{ text: 'EXECUTION STATUS', align: 'left' }},
            plotOptions: {{
                pie: {{ startAngle: -90, endAngle: 90, offsetY: 10 }}
            }},
            grid: {{ padding: {{ bottom: -150, top: 30 }} }},
            legend: {{ position: 'bottom' }}
        }};
        new ApexCharts(document.querySelector("#piechart"), pieOptions).render();

        // Bar Chart
        var barOptions = {{
            series: [{{
                name: 'Chrome',
                data: {chrome_durations},
                color: "#0062B2"
            }}],
            chart: {{ type: 'bar', height: 250 }},
            title: {{ text: 'EXECUTION TIME (seconds)', align: 'left' }},
            plotOptions: {{
                bar: {{ horizontal: false, columnWidth: '55%', endingShape: 'rounded' }}
            }},
            dataLabels: {{ enabled: false }},
            xaxis: {{ categories: {list(range(1, len(suite_names) + 1))} }},
            yaxis: {{ title: {{ text: 'Time (s)' }} }},
            tooltip: {{
                y: {{ formatter: function(val) {{ return val.toFixed(2) + " seconds" }} }},
                x: {{ formatter: function(val) {{ return {suite_names}[val-1] }} }}
            }}
        }};
        new ApexCharts(document.querySelector("#barchart"), barOptions).render();
    </script>'''


def generate_custom_report(behave_json_path: str) -> str:
    """Utility function to generate report"""
    generator = ReportGenerator()
    return generator.generate_report(behave_json_path)
