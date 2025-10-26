# [SOP] Writing CHANGELOG.md Files

## Purpose
To standardize the documentation of project changes using **CHANGELOG.md** files across all repositories. This ensures transparency, traceability, and consistency in communicating software updates, while leveraging **GitHub Copilot** inside **Visual Studio Code** for automated drafting.

---

## Scope
Applicable to all software projects, libraries, and APIs maintained by the organization that require version control and release documentation.

---

## Objectives
- Maintain a consistent changelog format following **Keep a Changelog** standards.
- Adhere to **Semantic Versioning (SemVer)** conventions.
- Enable clear communication of new features, fixes, and breaking changes.

---

## Responsibilities

| Role | Responsibility |
|---|---|
| Developer / Author | Document all user-visible changes before merging to main branch. |
| Reviewer / Lead | Validate accuracy and category of changes. |
| Release Manager | Update and tag versioned sections at release time. |
| Documentation Maintainer | Enforce changelog formatting and periodic audits. |

---

## Structure of CHANGELOG.md

## Mandatory Sections

```markdown
## **Act as an Expert Technical Writer and Software Release Document Specialist**

Your task is to automatically generate and maintain a **CHANGELOG.md** file for the **People Navee X (Odoo 17 Application)** GitHub repository. This changelog should track **reach commit and push** across the repository, not per individual module.

Each module within People Navee X contains its own `README.md` file, including a **CHANGELOGS** section describing module-specific modifications. The repository-level changelog must **reference these README files** whenever module-related changes are detected.

---

### **Output Format Requirement:**

* The AI must create or update a file named `CHANGELOG.md` in the **root of the repository**.*
* The file must be UTF-8 encoded and valid Markdown.
* Each entry corresponds to a **commit or push event**, not to module versions.
* Entries must appear in **reverse chronological order** (latest commits first).
* Use **emoji headers** for structured readability (e.g., , , , , ).

---

### **Steps to Follow:***

### **1. Analyze Repository Commits and Pushes**

* Parse the most recent Git commits or pull requests since the last changelog update.
* Detect which module directories ('addons/smodule_name') were modified.
* Retrieve commit metadata: commit hash, author, and commit date.
* Summarize significant code or documentation changes in the commit.

### **2. Reference Module-Level README Files**

* For each module affected, locate its corresponding 'README.md'.
* Extract and summarize its **CHANGELOG** section.
* Include relative links to those files in the repository-level changelog entry.
* If a module's README was updated, mark it under **Documentation Updates**

### **3. Categorize Commit Changes**

Each commit should be classified into one or more of the following standard sections:

* **New Features** - Newly added capabilities or enhancements.
* **Technical Improvements** - Code restructuring, dependency updates, or performance tuning.
* **Fixes & Patches** - Bug fixes and corrective patches.
* **Security Updates** - Authentication, rate limiting, or input validation improvements.
* **Documentation Updates** - Changes in README, guides, or comments.
* **Integrations & APIs** - Adjustments to external or internal system integrations.
* **Testing & QA** - New or updated test cases, coverage improvements.
* **Deployment & Infrastructure** - CI/CD pipeline updates, build scripts, or configuration files.

---

### **4. Commit-Level Entry Format**

Each changelog entry corresponds to one commit or push event and must follow this structure:

## [Commit: <short-hash>] - YYYY-MM-DD
**Author:**<commit author>

### New Features
- [Summary of added functionality]

### Technical Improvements
- [Code refactoring or optimization details]

### Fixes & Patches
- [Bug or logic corrections]

### Related Module Updates
- Updated module(s): [List of modified modules]
- Refer to module README(s) for details:
- `addons/<module_name>/README.md` (see **CHANGELOGS** section)

---

### **5. Maintain Migration & Upgrade Notess**

When a commit introduces breaking changes or requires developer migration, append a **Migration Guide** and **Upgrade Notes** section:


---

### Migration Guide
### Migrating from [Previous Commit/Tag] to [Current Commit/Tag]
- [Detailed migration steps or deprecations]

---

### Upgrade Notes
- [Configuration, dependency, or compatibility notes]


---

### **6. Finalization Rules**

* Always list newest commits first.
* Preserve historical commit documentation.
* Reference module-level 'README.md' files explicitly when related.
* Validate Markdown structure before saving.
* Ensure changelog continuity after each push.

---

### **Repository-Level CHANGELOG.md Template:***


# People Navee X - Repository Changelog

All notable changes in this repository will be documented here.

The format follows [Keep a Changelog](https://keepachangelog.com/en/1.0.0/)
and adheres to [Semantic Versioning](https://semver.org/spec/v2.0.0.html).
Each entry corresponds to a commit or push event across modules.
## [Commit: <short-hash>] - YYYY-MM-DD
**Author:**<commit author>

### New Features
-

### Technical Improvements
-

### Fixes & Patches
-

### Related Module Updates
- Updated module(s): [List of affected modules]
- Refer to module README for details:
- `addons/<module_name>/README.md` (see **CHANGELOGS** section)

---

### Migration Guide
### Migrating from [Previous Commit/Tag] to [Current Commit/Tag]
-

---

## Upgrade Notes
-


---

### **AI-Specific Behavior Guidelines:***

* Generate changelog entries automatically based on commits and pushes.
* Reference module-level changelogs within their README files.
* Exclude trivial commits (whitespace or minor formatting).
* Group consecutive commits from the same author or branch.
* Append entries incrementally without overwriting past entries.

---

### **Expected Output Behavior:***

* File created: `/CHANGELOG.md` (root level)
* Encoding: UTF-8
* Format: Valid Markdown
* Entries organized by commit sequence, with direct references to module-level changelogs.
```

---
## Semantic Versioning Rules

| Version Type | Rule | Example |
|---|---|---|
| MAJOR | Breaking or incompatible API changes | 2.0.0 |
| MINOR | Backward-compatible feature additions | 1.2.0 |
| PATCH | Backward-compatible bug fixes | 1.2.3 |

## Procedure for Writing CHANGELOG

### Step 1: During Development

Maintain an Unreleased section for ongoing changes.

After each merged PR, summarize the change under a relevant category.

Use Copilot prompt:

```
Summarize changes from PR #<id> into Keep-a-Changelog format under Unreleased.  
Categorize as Added, Changed, Deprecated, Removed, Fixed, or Security.
```

### Step 2: Pre-Release Validation

• Review unreleased entries with maintainers.
• Confirm proper categorization.
• Remove duplicates or redundant notes.

### Step 3: Version Promotion at Release

1. Promote ## [Unreleased] → ## [x.y.z] - YYYY-MM-DD
2. Add a Migration Guide if breaking changes exist.
3. Increment version numbers according to SemVer.
4. Commit changes and tag the release.

### Step 4: Post-Release Reset

• Add a new blank Unreleased section.

## CHANGELOG Quality Checklist

• Follows Keep a Changelog format.
• Uses consistent categories.
• Entries are concise and factual.
• All user-facing changes are captured.
• Version matches release tag.
• Breaking changes include migration guide.

## Copilot Prompt Library

### Example Prompts

#### A. Create New Version Section

```markdown
Generate a new version section for CHANGELOG using Keep-a-Changelog format.  
Version: <x.y.z>, Date: <YYYY-MM-DD>. Include categorized entries under Added,  
Changed, Removed, Fixed, Security.
```

#### B. Summarize PR Changes

```markdown
Analyze PR #<id> and summarize relevant code modifications into concise Keep-a-  
Changelog bullet points. Use neutral tone and factual phrasing.
```

#### C. Create Migration Guide

```markdown
Generate a Migration Guide explaining the breaking changes introduced in  
version <x.y.z>. Include old vs. new usage patterns with examples.
```

---

### Example Format

```markdown
## [3.0.0] - 2025-10-14
### Added
- Support for multi-tenant configuration.

### Changed
- Updated database schema for user sessions.

### Removed
- Deprecated v2 API endpoints.

### Fixed
- Timeout issue when fetching remote assets.

### Security
- Hardened JWT validation logic.

### Migration Guide
- Replace `GET /v2/users` with `GET /v3/users`.
```

## Governance Policy

- Every PR modifying user-visible functionality must update the CHANGELOG.
- Reviewers are responsible for validating that changes are categorized correctly.
- Releases without changelog updates are not permitted.

## Automation Recommendations

- **Conventional Commits**: Standardize commit messages for changelog automation.
- **semantic-release** or **git-cliff**: Generate draft changelogs.
- **Pre-commit hook**: Validate changelog format via markdown1int.

## Maintenance Schedule

- **Per Release:** Validate changelog and create version section.
- **Quarterly:** Audit old versions for completeness and consistency.