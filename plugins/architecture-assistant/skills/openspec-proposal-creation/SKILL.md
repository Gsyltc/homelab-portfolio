---
name: openspec-proposal-creation
description: Creates structured change proposals with specification deltas for new features, breaking changes, or architecture updates. Use when planning features, creating proposals, speccing changes, introducing new capabilities, or starting development workflows. Triggers include "openspec proposal", "create proposal", "plan change", "spec feature", "new capability", "add feature planning", "design spec".
---

# Specification Proposal Creation

Creates comprehensive change proposals following spec-driven development methodology.

## Quick Start

Creating a spec proposal involves three main outputs:
1. **proposal.md** - Why, what, and impact summary
2. **tasks.md** - Numbered implementation checklist
3. **spec-delta.md** - Formal requirement changes (ADDED/MODIFIED/REMOVED)

**Basic workflow**: Generate change ID → scaffold directories → draft proposal → create spec deltas → validate structure

## Workflow

- Step 1: Review existing specifications
- Step 2: Generate unique change ID
- Step 3: Scaffold directory structure
- Step 4: Draft proposal.md (Why/What/Impact)
- Step 5: Create tasks.md implementation checklist
- Step 6: Write spec deltas with EARS format
- Step 6b: Cite the registry identifiers (specs ↔ business needs ↔ requirements)
- Step 7: Validate proposal structure (greps de l'étape 7 → opérations > 0, scénarios et exigences listés)
- Step 8: Hand over for validation

### Step 1: Review existing specifications

Before creating a proposal, understand the current state:

```bash
# List all existing specs
find openspec/specs -name "spec.md" -type f

# List active changes to avoid conflicts
find openspec/changes -maxdepth 1 -type d -not -path "*/archive"

# Search for related requirements
grep -r "### Requirement:" openspec/specs/
```

### Step 2: Generate unique change ID

Choose a descriptive, URL-safe identifier:

**Format**: `add-<feature>`, `fix-<issue>`, `update-<component>`, `remove-<feature>`

**Examples**:
- `add-user-authentication`
- `fix-payment-validation`
- `update-api-rate-limits`
- `remove-legacy-endpoints`

**Validation**: Check for conflicts:
```bash
ls openspec/changes/ | grep -i "<proposed-id>"
```

### Step 3: Scaffold directory structure

Create the change folder with standard structure:

```bash
# Replace {change-id} with actual ID
mkdir -p openspec/changes/{change-id}/specs/{capability-name}
```

**Example**:
```bash
mkdir -p openspec/changes/add-user-auth/specs/authentication
```

### Step 4: Draft proposal.md

Use the template at [templates/proposal.md](templates/proposal.md) as starting point.

**Required sections**:
- **Why**: Problem or opportunity driving this change
- **What Changes**: Bullet list of modifications
- **Impact**: Affected specs, code, APIs, users

**Tone**: Clear, concise, decision-focused. Avoid unnecessary background.
**Language** : Use French Language for writing proposal

### Step 5: Create tasks.md implementation checklist

Break implementation into concrete, testable tasks. Use the template at [templates/tasks.md](templates/tasks.md).

**Format**: tasks are grouped by specialist, each task numbered and checkable.
```markdown
# Tâches : {change-id}

## {Nature du spécialiste}

- [ ] 1.1 [First concrete task] (requirement : {Requirement name})
- [ ] 1.2 [Test task]
```

**Best practices**:
- List only the work needed: writing, validating and archiving the proposal are not tasks
- Group related tasks of one specialist (same capability or document, tasks that follow each other); one group is one unit of work
- Each task is independently completable and links to its requirements
- Order by dependencies (database before API, etc.)
- Use French Language for writing tasks

### Step 6: Write spec deltas with EARS format

This is the most critical step. Spec deltas use **EARS format** (Easy Approach to Requirements Syntax).

**For complete EARS guidelines**, see [reference/EARS_FORMAT.md](reference/EARS_FORMAT.md)

**Delta operations**:
- `## ADDED Requirements` - New capabilities
- `## MODIFIED Requirements` - Changed behavior (include full updated text)
- `## REMOVED Requirements` - Deprecated features

**Basic requirement structure**:
```markdown
## ADDED Requirements

### Requirement: User Login
WHEN a user submits valid credentials,
the system SHALL authenticate the user and create a session.

#### Scenario: Successful Login
GIVEN a user with email "user@example.com" and password "correct123"
WHEN the user submits the login form
THEN the system creates an authenticated session
AND redirects to the dashboard
```

**For validation patterns**, see [reference/VALIDATION_PATTERNS.md](reference/VALIDATION_PATTERNS.md)

### Step 6b: Cite the registry identifiers (specs ↔ business needs ↔ requirements)

Each requirement and scenario MUST be traceable to the **registry** `documentation/03-besoins_affaires_exigences.md`
(business needs `BA-nnn`, requirements `EX-nnn`, MoSCoW priority, domain). The registry and its traceability matrix
are the **only** matrix: do not build a second one in `proposal.md`.

1. On every requirement of the spec deltas, fill the annotations introduced by the
   [spec-delta template](templates/spec-delta.md):
   - **Priorité MoSCoW** : `Must` / `Should` / `Could` / `Won't`, as recorded in the registry
   - **Besoin d'affaires amont** : the `BA-nnn` identifier of the registry
   - **Exigence** : the `EX-nnn` identifier of the registry
2. On every scenario, fill the `> Tracé vers : {BA-nnn / EX-nnn}` line.
3. Never invent an identifier: a business need or requirement missing from the registry is first added to it
   (stage `requirements-analysis`, validated by the human), then cited.

> The architecture coordinator reads the registry matrix (not the proposal) for the **Besoins (MoSCoW)** element of the
> checklist; the `traceability` sensor cross-checks it. The `Spécifications liées` column of the matrix points to the specs
> you write (`openspec/specs/<capability>/spec.md`, or the change under `openspec/changes/`).

**Rule — no orphans**: every scenario traces to a requirement; every requirement traces to a business need
and carries a MoSCoW priority. A scenario without a `Tracé vers` line, or a requirement without a MoSCoW
priority / business need, is an incomplete traceability chain and must be fixed before Step 7.

### Step 7: Validate proposal structure

Run these checks before presenting to user:

```markdown
Structure Checklist:
- [ ] Directory exists: `openspec/changes/{change-id}/`
- [ ] proposal.md has Why/What/Impact sections
- [ ] tasks.md has numbered task list (5-15 items)
- [ ] Spec deltas have operation headers (ADDED/MODIFIED/REMOVED)
- [ ] Requirements follow `### Requirement: <name>` format
- [ ] Each requirement carries a MoSCoW priority + its registry identifiers (`BA-nnn`, `EX-nnn`)
- [ ] Scenarios use `#### Scenario:` format (4 hashtags)
- [ ] Each scenario carries a `Tracé vers` line (`BA-nnn` / `EX-nnn`)
```

**Automated checks**:
```bash
# Count delta operations (should be > 0)
grep -c "## ADDED\|MODIFIED\|REMOVED" openspec/changes/{change-id}/specs/**/*.md

# Verify scenario format (should show line numbers)
grep -n "#### Scenario:" openspec/changes/{change-id}/specs/**/*.md

# Check requirement headers
grep -n "### Requirement:" openspec/changes/{change-id}/specs/**/*.md
```

### Step 8: Hand over for validation

Summarize the proposal clearly:

```markdown
## Proposal Summary

**Change ID**: {change-id}
**Scope**: {brief description}

**Files created**:
- openspec/changes/{change-id}/proposal.md
- openspec/changes/{change-id}/tasks.md
- openspec/changes/{change-id}/specs/{capability}/spec-delta.md

**Next steps**:
Review the proposal. Nothing is implemented before it is validated; once it is, the task groups are carried out by their specialists.
```

## Critères de complétion

- [ ] `ls openspec/changes/{change-id}/` liste `proposal.md`, `tasks.md` et `specs/`
- [ ] `grep -c "## ADDED\|MODIFIED\|REMOVED" openspec/changes/{change-id}/specs/**/*.md` renvoie un total supérieur à 0
- [ ] `grep -n "#### Scenario:" openspec/changes/{change-id}/specs/**/*.md` liste des scénarios, chacun suivi d'une ligne `Tracé vers`
- [ ] `grep -n "### Requirement:" openspec/changes/{change-id}/specs/**/*.md` liste des exigences portant une priorité MoSCoW et des identifiants `BA-nnn`/`EX-nnn`
- [ ] Le récapitulatif « Proposal Summary » est remis, et la validation humaine explicite est consignée avant toute réalisation

Si un critère échoue, corriger puis relancer la validation avant de continuer.

## Advanced Topics

**EARS format details**: See [reference/EARS_FORMAT.md](reference/EARS_FORMAT.md)
**Validation patterns**: See [reference/VALIDATION_PATTERNS.md](reference/VALIDATION_PATTERNS.md)
**Complete examples**: See [reference/EXAMPLES.md](reference/EXAMPLES.md)

## Common Patterns

### Pattern 1: New feature proposal

When adding net-new capability:
- Use `ADDED Requirements` delta
- Include positive scenarios AND error handling
- Consider edge cases in scenarios

### Pattern 2: Breaking change proposal

When changing existing behavior:
- Use `MODIFIED Requirements` delta
- Include complete updated requirement text
- Document what changes and why in proposal.md
- Consider migration tasks in tasks.md

### Pattern 3: Deprecation proposal

When removing features:
- Use `REMOVED Requirements` delta
- Document removal rationale in proposal.md
- Include cleanup tasks in tasks.md
- Consider user migration in impact section

## Anti-Patterns to Avoid

**Don't**:
- Skip validation checks (always run grep patterns)
- Create proposals without reviewing existing specs first
- Use vague task descriptions ("Fix the thing")
- Write requirements without scenarios
- Forget error handling scenarios
- Mix multiple unrelated changes in one proposal

**Do**:
- Check for conflicts before creating change ID
- Write concrete, testable tasks
- Include positive AND negative scenarios
- Keep one concern per proposal
- Validate structure before presenting

## File Templates

All templates are in the `templates/` directory:
- [proposal.md](templates/proposal.md) - Proposal structure
- [tasks.md](templates/tasks.md) - Task checklist format
- [spec-delta.md](templates/spec-delta.md) - Spec delta template

## Reference Materials

- [EARS_FORMAT.md](reference/EARS_FORMAT.md) - Complete EARS syntax guide
- [VALIDATION_PATTERNS.md](reference/VALIDATION_PATTERNS.md) - Grep/bash validation
- [EXAMPLES.md](reference/EXAMPLES.md) - Real-world proposal examples

---

**Token budget**: This SKILL.md is approximately 450 lines, under the 500-line recommended limit. Reference files load only when needed for progressive disclosure.
