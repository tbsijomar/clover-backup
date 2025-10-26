# [SOP] Writing README.md files

## Purpose
This SOP standardizes the structure and depth of README.md files for Odoo-based modules and Python applications, using the Custom Payroll module documentation as the structural benchmark. It ensures that all technical teams produce clear, consistent, and developer-ready documentation that supports quick onboarding, accurate setup, and seamless integration.

---
## Scope
This SOP applies to all Odoo modules and Python service repositories developed by the organization, including HR, Payroll, Accounting, and Integration systems.

---
## Objectives
- Standardize the technical documentation layout across all Odoo modules.
- Ensure readability for developers, functional consultants, and QA testers.
- Maintain alignment with production-grade documentation similar to Custom Payroll.
- Support AI-assisted generation using GitHub Copilot and automated linting in VS Code.

---
## Structure of README.md
### 1. Module Overview
Provide a clear, descriptive summary of the module’s purpose and functionality.
Mandatory Elements:
- High-level overview of business purpose
- List of main functional highlights
- Clarify target Odoo version (e.g., Odoo 17)

Example:

```markdown
## 1. Module Overview
**Purpose:** The Custom Payroll module extends Odoo Payroll with Philippine-specific functionality such as SSS, PHIC, and HDMF computations.
**Key Features:**
- Advanced overtime tracking and calculations
- Payroll adjustment processing with detailed logs
- Loan integration and multi-frequency support
```

---
### 2. Dependencies
List all Odoo modules and Python libraries required to run the module.
Sections:
- Odoo Module Dependencies — List dependent Odoo modules (e.g., hr_payroll, hr_loan_application).
- External Libraries — List external Python libraries (e.g., babel, pytz, dateutil).

Example:

```markdown
## 2. Dependencies
- Odoo Modules: `payroll`, `hr_payroll_entry`, `custom_overtime_approval`
- Python Libraries: `babel`, `pytz`, `dateutil`
```

---
### 3. Folder Structure
Document all critical directories, subdirectories, and files.
 Use fenced code blocks for indentation and clarity.

```markdown
## 3. Folder Structure
/custom_module
 |-- __manifest__.py
 |-- models/
 |-- views/
 |-- security/
 |-- data/
```
Include one-line notes explaining the role of each directory.

---
### 4. Data Flow & Architecture
Explain how the system processes data, referencing core models, and logic flows.
Required Components:
- Key Models (name and purpose)
- Process Flow (e.g., Employee → Payroll Period → Payslip)
- Optional: Mermaid diagram for visual data flow

Example:

```markdown
## 4. Data Flow & Architecture
1. Payroll setup configuration
2. Payslip generation and validation
3. Adjustment processing
4. Report generation
```

---
### 5. Security & Access Control
Summarize access rules and permissions.
- Model-level permissions (ir.model.access.csv)
- Restricted views and approval roles
- Access isolation per company

Example:

```markdown
## 5. Security & Access Control
- Only authorized HR and Payroll Managers can access adjustment logs.
- Access control configured via Odoo’s security groups.
```

---
### 6. Configuration & Setup
Provide complete configuration and installation steps.
- Pre-installation requirements
- Post-installation setup (menu, company setup, rate table configuration)
- Required data imports

Example:

```markdown
## 6. Configuration & Setup
1. Install dependencies
2. Update apps list and install the module
3. Configure SSS, PHIC, and HDMF tables
4. Set payroll period and company-specific settings
```

---
### 7. Security & Best Practices
Document validation, constraint, and performance handling.
Subtopics:
- Validation and exception handling
- Optimization for large datasets
- Indexing and batch processing

Example:

```markdown
## 7. Security & Best Practices
- Uses indexed fields for large batch operations.
- Employs constraint checking for transaction types.
- Validates payroll periods and employee groups.
```

---
### 8. Testing Strategy
Outline the full test coverage methodology.
Required Tests:
- Unit tests (contribution calculations)
- Integration tests (payslip workflows)
- UAT and performance tests

Example:

```markdown
## 8. Testing Strategy
pytest tests/  # Run full suite
pytest tests/test_hr_payslip.py -v  # Run specific tests
```

---
### 9. Deployment & Configuration
Explain how to deploy the module to production and configure environment variables.
Sections:
- Deployment Steps
- Configuration Parameters
- Post-deployment testing

Example:

```markdown
Deploy module via Odoo Apps
Update schema using developer mode
Configure environment and backup settings
```

---
### 10. Extensibility Ideas
List potential enhancements and integrations.

Example:

```markdown
## 10. Extensibility Ideas
- Integration with attendance system
- Payroll dashboard analytics
- API integration with banks
```

---
### 11. Changelog
Track key version changes.
 Use a table with Version, Date, Author, and Notes columns.

```markdown
## 11. Changelog
| Version | Date | Author | Notes |
|----------|------|---------|--------|
| 17.0.1.0.0 | 2025-08-08 | Savvycom | Initial release |
```

---
### 12. License
Clearly specify the license used.

Example:

```markdown
## 12. License
This module is licensed under LGPL-3.
```

---
### 13. Quick Start Guide
Summarize steps for new users to start using the module immediately.

Example:

```markdown
## 13. Quick Start
1. Install module via Apps
2. Log in → HR → Payroll
3. Generate test payslip
```

---
### 14. Technical Notes
List key functions, fields, or logic references for developers.

Example:

```markdown
## Technical Notes
- `calculate_sss_old()` - SSS computation logic
- `compute_sheet()` - Main payslip calculation
- `get_inputs()` - Payroll entry aggregation
```

---
## Workflow for Generating README.md
### Step 1: Draft with Copilot
Prompt:

```markdown
**Act as an expert Odoo 17 Technical Architect and Documentation Specialist.** Your task is to generate detailed, developer-focused documentation for the provided Odoo 17 module. Analyze the entire `{module}` to ensure accuracy.

**Output Format Requirement:**
- The AI must create a new file named `README.md` (if it doesn't exist) inside the `{module}` directory.
- Do **not** display the raw markdown content in chat; instead, **write the file directly** to the codebase.
- Ensure the file is UTF-8 encoded and follows standard Markdown syntax.

**Steps to Follow:**

1. **Scan & Dependencies:**
    * Inspect `__manifest__.py` for module name, version, and dependencies.
    * Identify external libraries (Python/JS) used, aside from the standard Odoo stack.

2. **Code & Structure:**
    * Review module directories (`models`, `controllers`, `views`, `static`, etc.) and their purpose.
    * Analyze Python files for model fields, ORM methods, and business logic.
    * Review XML files for UI structures (forms, lists, kanban) and controllers for web endpoints.
    * Check security files (`ir.model.access.csv`, `security.xml`) for user access control.

3. **Create and Save README.md:**
    * Generate the documentation in the following structure.
    * Save the file at `{module}`.

4. **Documentation Structure:**

---

### **Module Documentation: `[Insert Module's Technical Name]`**

#### **Document Metadata**
- **Document Version:** `[Insert Document Version]`
- **Last Updated Date:** `[Insert Date]`
- **Current People Navee Version:** `[Insert People Navee Version]`

#### **1. Module Overview**
- **Purpose:** One-paragraph summary of the module and the problem it solves.
- **Key Features:** Bullet points of the primary functionalities.

#### **2. Dependencies**
- **Odoo Module Dependencies:** List modules in `depends` from `__manifest__.py` with explanations.
- **External Libraries:** List non-standard Python/JS libraries and their versions.

#### **3. Folder Structure**
Provide a tree-like structure of the module with brief descriptions for key files.

Example:
```markdown
/my_module
 |-- manifest.py # Module metadata
 |-- models/ # Core business models
 |-- views/ # User interface (forms, lists)
 |-- security/ # Access control
```

#### **4. Data Flow & Architecture**

* **Core Models:** List and describe key models.
* **User Interaction Flow:** Describe the typical user journey, from accessing a menu to triggering business logic.
* **Data Logic Diagram:** Use a Mermaid JS ```graph TD``` diagram to visualize data flow between models, views, and controllers.

#### **5. Security & Access Control**

* **Access Control:** Describe security rules and user roles.
* **Public vs. Authenticated Access:** Define which models/views are exposed publicly or require user authentication.

#### **6. Configuration & Setup**

Provide installation and configuration steps, including any parameters that need to be defined.

#### **7. Security & Best Practices**

* **Error Handling:** Document any error handling mechanisms.
* **Performance Considerations:** Discuss performance issues and optimization strategies.

#### **8. Testing Strategy**

Outline the testing approach (unit tests, integration tests, user testing).

#### **9. Deployment & Configuration**

Provide deployment and system parameter configuration steps.

#### **10. Extensibility Ideas**

* **Future Enhancements:** Suggest areas for improvement or additional features.
* **Integration Points:** Identify possible integration points with other modules or external systems.

#### **11. Changelog**

| Version | Date    | Author    | Notes           |
| ------- | ------- | --------- | --------------- |
| 1.0     | \[Date] | \[Author] | Initial release |

#### **12. License**

Specify the module's license (e.g., LGPL-3).

#### **13. Quick Start**

1. Install the module.
2. Log into Odoo backend.
3. Access the feature via \[location/URL].
4. Verify functionality.
```

### Step 2: Verify & Edit
Ensure every command, field, and model reference is validated through live testing.
### Step 3: Format & Review
Run markdownlint and prettier. Validate against checklist.
### Step 4: Peer Review & Merge
Submit PR for review before tagging release.

---
Quality Checklist
[]  Module overview includes purpose and features.
[]  Folder structure matches actual repo.
[]  Architecture and model descriptions are included.
[]  Testing commands verified.
[]  Changelog and license present.
