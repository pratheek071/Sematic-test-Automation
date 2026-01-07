"""
Feature Writer Tool - FULL AI-POWERED Natural Language to Gherkin Converter
Uses AWS Bedrock Nova Pro LLM to intelligently generate Gherkin feature files
"""
from crewai.tools import BaseTool
from crewai import LLM
from typing import Type
from pydantic import BaseModel, Field
import os
import re
from datetime import datetime


class FeatureWriterInput(BaseModel):
    """Input for Feature Writer Tool"""
    test_description: str = Field(..., description="Natural language description of the test")
    website_url: str = Field(..., description="The website URL to test")
    feature_name: str = Field(default="test_feature", description="Name for the feature file")


class FeatureWriterTool(BaseTool):
    name: str = "AI Feature File Writer"
    description: str = """
    FULL AI-POWERED natural language to Gherkin converter using AWS Bedrock Nova Pro LLM.
    Intelligently converts ANY test description into proper Gherkin feature files.
    Uses AI to understand context, parse numbered lists, handle complex workflows, and generate valid Gherkin syntax.
    NO TEMPLATES - pure AI generation. Supports: numbered lists, multiple scenarios, position-based actions, navigation flows.
    """
    args_schema: Type[BaseModel] = FeatureWriterInput
    
    def _get_llm(self):
        """Lazy initialization of LLM for AI generation"""
        if not hasattr(self, '_llm_instance'):
            aws_region = os.getenv("AWS_DEFAULT_REGION", "us-east-1")
            self._llm_instance = LLM(
                model="bedrock/amazon.nova-pro-v1:0",
                region_name=aws_region,
                temperature=0.2,  # Lower temperature for more consistent Gherkin syntax
                max_tokens=4096,
            )
        return self._llm_instance
    
    def _run(self, test_description: str, website_url: str, feature_name: str = "test_feature") -> str:
        try:
            os.makedirs("features", exist_ok=True)
            os.makedirs("features/steps", exist_ok=True)
            
            clean_name = re.sub(r'[^a-zA-Z0-9_]', '_', feature_name.lower())[:50]
            feature_file_path = f"features/{clean_name}.feature"
            
            # Use AI to generate Gherkin feature file
            feature_content = self._ai_generate_feature(test_description, website_url, feature_name)
            
            with open(feature_file_path, 'w', encoding='utf-8') as f:
                f.write(feature_content)
            
            scenario_count = feature_content.count("Scenario:")
            
            return str({
                "status": "success",
                "feature_file": feature_file_path,
                "message": f"AI-generated feature file created with {scenario_count} scenario(s)",
                "scenarios": scenario_count
            })
        except Exception as e:
            return str({"status": "error", "message": str(e)})
    
    def _ai_generate_feature(self, test_description: str, website_url: str, feature_name: str) -> str:
        """Use AI LLM to generate Gherkin feature file from natural language"""
        
        prompt = f"""You are an expert BDD (Behavior-Driven Development) test writer. Convert the following test description into a proper Gherkin feature file.

TEST DESCRIPTION:
{test_description}

WEBSITE URL: {website_url}
FEATURE NAME: {feature_name}

REQUIREMENTS:
1. Create a valid Gherkin feature file with proper syntax
2. Use Background section for common setup (browser open, navigate to URL)
3. **CRITICAL SCENARIO DETECTION:**
   - If description contains semicolons (;) or format "Name: description; Name: description" → Create MULTIPLE scenarios
   - If description contains numbered lists (1., 2., 3.) → Create ONE scenario with sequential steps
   - Each scenario should have a clear, descriptive name
4. **SCENARIO NAMING:** If format is "Test Case Name: description", use "Test Case Name" as scenario name
5. Use SIMPLE, DIRECT step language (avoid "the user" prefix - use "I" or direct actions):
   - GOOD: "I navigate to X" or "Navigate to X"
   - BAD: "the user navigates to X"
   - GOOD: "I search for 'X'" or "Search for 'X'"
   - BAD: "the user searches for X"
6. Support these step types:
   - Navigation: "I navigate to X", "Navigate to X", "I navigate back", "Navigate back"
   - Search: "I search for 'X'", "Search for 'X'"
   - Click: "I click on X", "Click on X", "I click on the first search result"
   - Scroll: "I scroll down", "Scroll down", "I scroll up"
   - Verify: "I should see X", "Verify X", "Verify search results are displayed", "Verify content is visible"
7. Use proper Gherkin keywords: Given, When, Then, And, But
8. Include proper indentation (2 spaces for steps)
9. Add scenario tags: @smoke @scenario1, @scenario2, etc. (increment for each scenario)
10. Keep step text concise and natural
11. **MULTIPLE SCENARIOS:** Each scenario must be independent and complete

EXAMPLES:
- Single scenario: "1. Navigate to DuckDuckGo 2. Search for 'test' 3. Click first result"
  → ONE scenario with 3 steps

- Multiple scenarios: "Login Test: navigate to login, enter credentials; Search Test: search for Python, click result"
  → TWO separate scenarios:
  Scenario: Login Test
  Scenario: Search Test

- Format "Name: description; Name: description" → Create separate scenarios for each

- Background should use: "Given the browser is open" and "And I navigate to URL"

Generate ONLY the Gherkin feature file content. Start with "# Auto-generated feature file" comment and timestamp."""

        try:
            # Call LLM to generate Gherkin
            llm = self._get_llm()
            response = llm.call(prompt)
            
            # Extract Gherkin content from response
            gherkin_content = str(response).strip()
            
            # Clean up response - remove markdown code blocks if present
            if "```gherkin" in gherkin_content:
                gherkin_content = re.sub(r'```gherkin\s*\n', '', gherkin_content)
                gherkin_content = re.sub(r'\n```\s*$', '', gherkin_content)
            elif "```" in gherkin_content:
                gherkin_content = re.sub(r'```\s*\n', '', gherkin_content)
                gherkin_content = re.sub(r'\n```\s*$', '', gherkin_content)
            
            # Ensure it starts with comment
            if not gherkin_content.startswith("#"):
                timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                gherkin_content = f"# Auto-generated feature file\n# Created: {timestamp}\n# URL: {website_url}\n\n{gherkin_content}"
            
            # Ensure proper Background section
            if "Background:" not in gherkin_content:
                # Add Background if missing
                lines = gherkin_content.split('\n')
                feature_line_idx = -1
                for i, line in enumerate(lines):
                    if line.startswith("Feature:"):
                        feature_line_idx = i
                        break
                
                if feature_line_idx >= 0:
                    insert_idx = feature_line_idx + 4  # After Feature description
                    background = f"""  Background:
    Given the browser is open
    And I navigate to "{website_url}"

"""
                    lines.insert(insert_idx, background)
                    gherkin_content = '\n'.join(lines)
            
            # Post-process: Clean up "the user" patterns to simpler "I" format
            gherkin_content = self._post_process_gherkin(gherkin_content)
            
            return gherkin_content.strip() + "\n"
            
        except Exception as e:
            # Fallback to template-based generation if AI fails
            print(f"AI generation failed, using fallback: {e}")
            return self._generate_feature_content(test_description, website_url, feature_name)
    
    def _post_process_gherkin(self, content: str) -> str:
        """Post-process AI-generated Gherkin to improve readability"""
        
        # Replace "the user" patterns with simpler "I" format
        replacements = [
            (r'the user navigates to', 'I navigate to'),
            (r'the user searches for', 'I search for'),
            (r'the user clicks on', 'I click on'),
            (r'the user scrolls', 'I scroll'),
            (r'the user types', 'I type'),
            (r'the user enters', 'I enter'),
            (r'the user should see', 'I should see'),
            (r'the result page should load correctly', 'Verify the result page loads correctly'),
            (r'search results should be displayed', 'Verify search results are displayed'),
            (r'page content should be visible', 'Verify page content is visible'),
        ]
        
        for pattern, replacement in replacements:
            content = re.sub(pattern, replacement, content, flags=re.IGNORECASE)
        
        return content
    
    def _split_into_scenarios(self, description: str) -> list:
        """Split input into scenarios - OPTIMIZED for batch API and better differentiation."""
        description = description.strip()
        
        # PRIORITY 1: Explicit scenario markers with names (e.g., "Login Test: navigate...; Search Test: search...")
        # This pattern handles batch API format: "Test Case Name: description; Another Test: description"
        if re.search(r'[A-Za-z][A-Za-z0-9\s]+:\s+', description):
            # Check if it's multiple test cases with names (pattern: "Name: desc; Name: desc")
            parts = re.split(r'(?<=[^:])\s*;\s*(?=[A-Za-z][A-Za-z0-9\s]+:)', description)
            if len(parts) > 1:
                # Multiple scenarios with names
                scenarios = []
                for part in parts:
                    part = part.strip()
                    if ':' in part:
                        # Extract name and description
                        name_match = re.match(r'^([^:]+):\s*(.+)$', part, re.DOTALL)
                        if name_match:
                            scenarios.append(part)  # Keep full format for later parsing
                        else:
                            scenarios.append(part)
                    else:
                        scenarios.append(part)
                return [s.strip() for s in scenarios if s.strip()]
        
        # PRIORITY 2: Explicit scenario markers (e.g., "Scenario 1:", "Test 1:", "TC 1:")
        if re.search(r'(?:Scenario|Test|TC)\s*\d*\s*[:\-]', description, re.IGNORECASE):
            parts = re.split(r'(?:Scenario|Test|TC)\s*\d*\s*[:\-]\s*', description, flags=re.IGNORECASE)
            return [p.strip() for p in parts if p.strip()]
        
        # PRIORITY 3: Semicolons - multiple independent scenarios (batch API fallback)
        if ';' in description:
            parts = [p.strip() for p in description.split(';') if p.strip()]
            if len(parts) > 1:
                # Check if parts look like separate scenarios (not just steps)
                # If parts contain colons with names, they're likely scenarios
                has_names = sum(1 for p in parts if ':' in p and len(p.split(':')[0].strip()) < 50)
                if has_names >= len(parts) * 0.5:  # 50% or more have names
                    return parts
                # Otherwise, check if they're independent (not sequential steps)
                action_keywords = ['click', 'navigate', 'enter', 'type', 'search', 'verify', 'see', 'scroll', 'wait']
                independent_count = sum(1 for p in parts if not any(kw in p.lower()[:30] for kw in action_keywords))
                if independent_count >= len(parts) * 0.4:  # 40% or more are independent
                    return parts
        
        # PRIORITY 4: Numbered lists - treat as ONE scenario with sequential steps (NOT multiple scenarios!)
        if re.search(r'\d+[\.\)]\s+', description):
            # Keep as single scenario - the parser will extract steps from it
            return [description]
        
        # PRIORITY 5: Newlines with action keywords - likely sequential steps in one scenario
        if '\n' in description:
            lines = [l.strip() for l in description.split('\n') if l.strip()]
            if len(lines) > 1:
                # Check if lines contain action keywords (indicate sequential steps)
                action_keywords = ['click', 'navigate', 'enter', 'type', 'search', 'verify', 'see', 'scroll', 'wait']
                has_actions = sum(1 for line in lines if any(kw in line.lower() for kw in action_keywords))
                
                # If most lines have actions, treat as ONE scenario with multiple steps
                if has_actions >= len(lines) * 0.6:  # 60% or more lines have actions
                    return [description]
                
                # Check if lines look like separate scenarios (have names or are independent)
                has_names = sum(1 for line in lines if ':' in line and len(line.split(':')[0].strip()) < 50)
                if has_names >= len(lines) * 0.4:  # 40% or more have names
                    return lines
                
                # Otherwise, split into multiple scenarios if lines are substantial
                if len(lines) > 1 and all(len(l) > 5 for l in lines):
                    return lines
        
        # Default: single scenario
        return [description]
    
    def _generate_feature_content(self, description: str, url: str, name: str) -> str:
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        scenario_descriptions = self._split_into_scenarios(description)
        
        content = f"""# Auto-generated feature file
# Created: {timestamp}
# URL: {url}

Feature: {name.replace('_', ' ').title()}
  As a user
  I want to test the website functionality
  So that I can verify it works correctly

  Background:
    Given the browser is open
    And I navigate to "{url}"

"""
        
        for i, scenario_desc in enumerate(scenario_descriptions, 1):
            # OPTIMIZED: Extract scenario name from formatted string (e.g., "Test Case Name: description")
            scenario_name = None
            description_only = scenario_desc
            
            # Check if scenario has format "Name: description"
            if ':' in scenario_desc:
                name_match = re.match(r'^([^:]+):\s*(.+)$', scenario_desc, re.DOTALL)
                if name_match:
                    potential_name = name_match.group(1).strip()
                    description_only = name_match.group(2).strip()
                    # Validate name (should be reasonable length and not be the description)
                    if len(potential_name) < 70 and len(potential_name) > 2:
                        scenario_name = potential_name
            
            # If no name extracted, use description as name
            if not scenario_name:
                scenario_name = description_only[:70].replace('\n', ' ').replace('\r', ' ').replace('"', "'").strip()
            
            # Clean scenario name: remove newlines, replace quotes, limit length
            scenario_name = scenario_name.replace('\n', ' ').replace('\r', ' ').replace('"', "'").strip()
            # Remove multiple spaces
            scenario_name = ' '.join(scenario_name.split())
            if len(scenario_name) > 70:
                scenario_name = scenario_name[:67] + "..."
            
            # Validate: scenario name should not end with a partial quote or special char
            if scenario_name.endswith(("'", '"', ':', '-', '—')):
                scenario_name = scenario_name.rstrip("'\":-—").strip()
            
            # Parse steps from description only (not including the name part)
            steps = self._parse_description_to_steps(description_only)
            
            # Validate steps: ensure no malformed quotes or newlines in step values
            steps = self._validate_steps(steps)
            
            content += f"""  @smoke @scenario{i}
  Scenario: {scenario_name}
{steps}

"""
        
        return content.rstrip() + "\n"
    
    def _validate_steps(self, steps: str) -> str:
        """Validate and clean up step definitions to prevent Gherkin parser errors"""
        lines = steps.split('\n')
        validated_lines = []
        
        for line in lines:
            # Remove any stray newlines or carriage returns within quotes
            # IMPORTANT: Only rstrip() to preserve indentation!
            line = line.replace('\r', '').rstrip()
            
            # Ensure quotes are properly balanced
            if '"' in line:
                # Count quotes - should be even (balanced)
                quote_count = line.count('"')
                if quote_count % 2 != 0:
                    # Odd number of quotes - fix by adding closing quote
                    line = line + '"'
            
            # Remove any "Scenario" keyword that appears in step values (common bug)
            # But only if it's at the end or start of a quoted string
            if '"Scenario' in line or 'Scenario"' in line:
                # Remove stray "Scenario" text that got mixed into step values
                line = line.replace('Scenario"', '"').replace('"Scenario', '"')
            
            if line.strip():  # Only add non-empty lines (check stripped version)
                validated_lines.append(line)
        
        return '\n'.join(validated_lines)
    
    def _parse_description_to_steps(self, description: str) -> str:
        """Parse natural language to ordered Gherkin steps - OPTIMIZED for speed."""
        
        # FAST PATH: If numbered list detected, split first then parse each item
        if re.search(r'\d+[\.\)]\s+', description):
            return self._parse_numbered_list(description)
        
        actions = []
        
        # POSITION-BASED CLICK: "click on the first/second/2nd/3rd 'Button'"
        for match in re.finditer(
            r'click\s+(?:on\s+)?(?:the\s+)?(first|second|third|fourth|fifth|last|\d+(?:st|nd|rd|th)?)\s+["\']([^"\']+)["\']',
            description, re.IGNORECASE
        ):
            pos = self._parse_position(match.group(1))
            target = match.group(2).strip()
            actions.append((match.start(), 'click_nth', (target, pos)))
        
        # CONTEXT-AWARE CLICK: "click 'Button' near/next to/for 'Product'"
        for match in re.finditer(
            r'click\s+(?:on\s+)?["\']([^"\']+)["\']\s+(?:near|next\s+to|for|beside|by)\s+["\']([^"\']+)["\']',
            description, re.IGNORECASE
        ):
            target = match.group(1).strip()
            context = match.group(2).strip()
            actions.append((match.start(), 'click_near', (target, context)))
        
        # REGULAR CLICK: "click on 'Button'"
        for match in re.finditer(
            r'click\s+(?:on\s+)?(?:the\s+)?["\']([^"\']+)["\']',
            description, re.IGNORECASE
        ):
            # Skip if already matched as position/context click
            if not any(a[0] == match.start() for a in actions):
                actions.append((match.start(), 'click', match.group(1).strip()))
        
        # CLICK without quotes: "click Submit button"
        for match in re.finditer(
            r'click\s+(?:on\s+)?(?:the\s+)?([A-Z][a-zA-Z\s]+?)(?:\s+button|\s+link|,|;|\.|$)',
            description, re.IGNORECASE
        ):
            target = match.group(1).strip()
            if target and len(target) > 1 and target.lower() not in ['the', 'a', 'on', 'first', 'second']:
                if not any(a[0] == match.start() for a in actions):
                    actions.append((match.start(), 'click', target))
        
        # SEARCH
        for match in re.finditer(r'search\s+(?:for\s+)?["\']([^"\']+)["\']', description, re.IGNORECASE):
            actions.append((match.start(), 'search', match.group(1).strip()))
        for match in re.finditer(r'search\s+(?:for\s+)?(\w+(?:\s+\w+)?)', description, re.IGNORECASE):
            term = match.group(1).strip()
            if term.lower() not in ['for', 'the', 'a', 'and']:
                if not any(a[0] == match.start() for a in actions):
                    actions.append((match.start(), 'search', term))
        
        # ENTER/TYPE
        for match in re.finditer(
            r'(?:enter|type)\s+["\']([^"\']+)["\']\s+(?:in|into)\s+(?:the\s+)?["\']?([^"\']+?)["\']?\s*(?:field|box)?',
            description, re.IGNORECASE
        ):
            actions.append((match.start(), 'enter', (match.group(1).strip(), match.group(2).strip())))
        
        # VERIFY/SEE
        for match in re.finditer(r'(?:verify|see|check)\s+(?:that\s+)?["\']([^"\']+)["\']', description, re.IGNORECASE):
            actions.append((match.start(), 'verify', match.group(1).strip()))
        
        # SCROLL
        for match in re.finditer(r'scroll\s+(down|up|to\s+(?:the\s+)?(?:bottom|top))', description, re.IGNORECASE):
            actions.append((match.start(), 'scroll', match.group(1).strip()))
        
        # WAIT
        for match in re.finditer(r'wait\s+(?:for\s+)?(\d+)\s*(?:seconds?)?', description, re.IGNORECASE):
            actions.append((match.start(), 'wait', match.group(1)))
        
        # HOVER
        for match in re.finditer(r'hover\s+(?:on|over)\s+(?:the\s+)?["\']([^"\']+)["\']', description, re.IGNORECASE):
            actions.append((match.start(), 'hover', match.group(1).strip()))
        
        # Sort by position and remove duplicates
        actions.sort(key=lambda x: x[0])
        seen = set()
        unique_actions = []
        for pos, action_type, value in actions:
            key = f"{action_type}:{value}"
            if key not in seen:
                seen.add(key)
                unique_actions.append((action_type, value))
        
        # Generate steps
        steps = []
        for action_type, value in unique_actions:
            if action_type == 'click':
                steps.append(f'    When I click on "{value}"')
            elif action_type == 'click_nth':
                target, pos = value
                steps.append(f'    When I click on the {self._ordinal(pos)} "{target}"')
            elif action_type == 'click_near':
                target, context = value
                steps.append(f'    When I click on "{target}" near "{context}"')
            elif action_type == 'search':
                steps.append(f'    When I search for "{value}"')
            elif action_type == 'enter':
                text, field = value
                steps.append(f'    When I enter "{text}" in the "{field}" field')
            elif action_type == 'verify':
                steps.append(f'    Then I should see "{value}"')
            elif action_type == 'scroll':
                if 'down' in value:
                    steps.append('    When I scroll down')
                elif 'up' in value:
                    steps.append('    When I scroll up')
                else:
                    steps.append('    When I scroll to the bottom')
            elif action_type == 'wait':
                steps.append(f'    When I wait for {value} seconds')
            elif action_type == 'hover':
                steps.append(f'    When I hover over "{value}"')
        
        # Add verification if missing
        if not any('Then' in s for s in steps):
            quoted = re.findall(r'"([^"]+)"', description)
            if quoted:
                for q in reversed(quoted):
                    if not any(f'"{q}"' in s for s in steps):
                        steps.append(f'    Then I should see "{q}"')
                        break
                else:
                    steps.append('    Then I should see the expected content')
            else:
                steps.append('    Then I should see the expected content')
        
        return '\n'.join(steps) if steps else '    Then I should see the expected content'
    
    def _parse_numbered_list(self, description: str) -> str:
        """Parse numbered list format: 1. Action 2. Action 3. Action"""
        steps = []
        
        # Split by numbers (1., 2., 3. or 1) 2) 3))
        items = re.split(r'(?:^|\s)(\d+[\.\)])\s+', description)
        
        # Filter out empty strings and number markers, pair them with their content
        numbered_items = []
        for i in range(1, len(items), 2):  # Skip index 0 (text before first number)
            if i + 1 < len(items):
                number = items[i]
                content = items[i + 1].strip()
                if content:
                    numbered_items.append((number, content))
        
        # Parse each numbered item
        for num, item in numbered_items:
            item_lower = item.lower()
            
            # NAVIGATE (usually item 1, or explicit navigate - but not "navigate back")
            # Check this FIRST to avoid false matches
            if 'navigate' in item_lower and 'back' not in item_lower and 'to' in item_lower:
                # Already handled in Background, skip
                continue
            
            # NAVIGATE BACK (check after regular navigate)
            elif any(phrase in item_lower for phrase in ['navigate back', 'go back']):
                steps.append('    When I navigate back')
            elif 'back to' in item_lower:
                # "Navigate back to X" - do back then navigate
                back_match = re.search(r'back to\s+["\']?([^"\']+)["\']?', item, re.IGNORECASE)
                if back_match:
                    target = back_match.group(1).strip()
                    steps.append('    When I navigate back')
                    # If target is a website name, construct URL
                    if not target.startswith('http'):
                        if 'duckduckgo' in target.lower():
                            steps.append('    When I navigate to "https://duckduckgo.com"')
                        else:
                            steps.append(f'    When I navigate to "https://{target.lower()}"')
                    else:
                        steps.append(f'    When I navigate to "{target}"')
                else:
                    steps.append('    When I navigate back')
            
            # CLICK ON FIRST/SECOND/THIRD RESULT (check before regular click)
            elif re.search(r'click\s+(?:on\s+)?(?:the\s+)?(first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th)\s+(?:search\s+)?result', item_lower):
                pos_match = re.search(r'(first|second|third|fourth|fifth|1st|2nd|3rd|4th|5th)', item_lower)
                if pos_match:
                    pos_str = pos_match.group(1)
                    pos_num = self._parse_position(pos_str)
                    ordinal = self._ordinal(pos_num)
                    steps.append(f'    When I click on the {ordinal} search result')
            
            # CLICK (regular click - but not on numbered result)
            elif 'click' in item_lower and not re.search(r'click\s+(?:on\s+)?(?:the\s+)?(first|second|third)', item_lower):
                # Extract quoted target
                click_match = re.search(r'click\s+(?:on\s+)?(?:the\s+)?["\']([^"\']+)["\']', item, re.IGNORECASE)
                if click_match:
                    steps.append(f'    When I click on "{click_match.group(1).strip()}"')
                else:
                    # Extract unquoted target
                    click_match = re.search(r'click\s+(?:on\s+)?(?:the\s+)?([A-Z][a-zA-Z\s]+?)(?:\s+button|\s+link|$)', item, re.IGNORECASE)
                    if click_match:
                        target = click_match.group(1).strip()
                        if target.lower() not in ['the', 'first', 'second', 'third']:
                            steps.append(f'    When I click on "{target}"')
            
            # SCROLL (check early, before other keywords)
            elif 'scroll' in item_lower:
                if 'down' in item_lower:
                    steps.append('    When I scroll down')
                elif 'up' in item_lower:
                    steps.append('    When I scroll up')
                elif 'bottom' in item_lower:
                    steps.append('    When I scroll to the bottom')
                elif 'top' in item_lower:
                    steps.append('    When I scroll to the top')
                else:
                    steps.append('    When I scroll down')
            
            # VERIFY/CHECK (must start with these keywords or have them prominently)
            elif re.match(r'^\s*(verify|check|confirm|ensure)', item_lower):
                # Extract what to verify
                if 'search results' in item_lower or 'results' in item_lower:
                    steps.append('    Then Verify search results appear')
                elif 'content' in item_lower or 'visible' in item_lower:
                    steps.append('    Then Verify content is visible')
                elif 'page' in item_lower and 'load' in item_lower:
                    steps.append('    Then Verify results page loads')
                elif 'page' in item_lower:
                    steps.append('    Then Verify results page loads')
                else:
                    # Try to extract quoted content
                    verify_match = re.search(r'["\']([^"\']+)["\']', item)
                    if verify_match:
                        steps.append(f'    Then I should see "{verify_match.group(1).strip()}"')
                    else:
                        steps.append('    Then I should see the expected content')
            
            # SEARCH
            elif 'search' in item_lower:
                # Extract quoted search term
                search_match = re.search(r'search\s+(?:for\s+)?["\']([^"\']+)["\']', item, re.IGNORECASE)
                if search_match:
                    steps.append(f'    When I search for "{search_match.group(1).strip()}"')
                else:
                    # No quotes, try to extract search term
                    search_match = re.search(r'search\s+(?:for\s+)?(.+?)(?:\s+and|\s+then|$)', item, re.IGNORECASE)
                    if search_match:
                        term = search_match.group(1).strip().rstrip('.,;')
                        steps.append(f'    When I search for "{term}"')
            
            # CLICK
            elif 'click' in item_lower:
                # Extract quoted target
                click_match = re.search(r'click\s+(?:on\s+)?(?:the\s+)?["\']([^"\']+)["\']', item, re.IGNORECASE)
                if click_match:
                    steps.append(f'    When I click on "{click_match.group(1).strip()}"')
                else:
                    # No quotes, try to extract target
                    click_match = re.search(r'click\s+(?:on\s+)?(?:the\s+)?([A-Z][a-zA-Z\s]+?)(?:\s+button|\s+link|$)', item, re.IGNORECASE)
                    if click_match:
                        target = click_match.group(1).strip()
                        steps.append(f'    When I click on "{target}"')
            
            # TYPE/ENTER
            elif any(word in item_lower for word in ['type', 'enter', 'input', 'fill']):
                # Extract text and field
                type_match = re.search(r'(?:type|enter|input|fill)\s+["\']([^"\']+)["\']\s+(?:in|into)\s+(?:the\s+)?["\']?([^"\']+?)["\']?(?:\s+field|\s+box)?', item, re.IGNORECASE)
                if type_match:
                    text, field = type_match.groups()
                    steps.append(f'    When I enter "{text.strip()}" in the "{field.strip()}" field')
            
            # WAIT
            elif 'wait' in item_lower:
                wait_match = re.search(r'wait\s+(?:for\s+)?(\d+)', item, re.IGNORECASE)
                if wait_match:
                    steps.append(f'    When I wait for {wait_match.group(1)} seconds')
        
        # Add default verification if none exists
        if not any('Then' in s for s in steps):
            steps.append('    Then I should see the expected content')
        
        return '\n'.join(steps) if steps else '    Then I should see the expected content'
    
    def _parse_position(self, pos_str: str) -> int:
        """Convert position string to number."""
        pos_str = pos_str.lower().strip()
        ordinals = {'first': 1, 'second': 2, 'third': 3, 'fourth': 4, 'fifth': 5, 'last': -1}
        if pos_str in ordinals:
            return ordinals[pos_str]
        # Handle "1st", "2nd", etc.
        num = re.match(r'(\d+)', pos_str)
        return int(num.group(1)) if num else 1
    
    def _ordinal(self, n: int) -> str:
        """Convert number to ordinal string."""
        if n == -1:
            return "last"
        ordinals = {1: 'first', 2: 'second', 3: 'third', 4: 'fourth', 5: 'fifth'}
        if n in ordinals:
            return ordinals[n]
        suffix = 'th' if 11 <= n <= 13 else {1: 'st', 2: 'nd', 3: 'rd'}.get(n % 10, 'th')
        return f"{n}{suffix}"
