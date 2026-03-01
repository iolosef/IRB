import streamlit as st
from datetime import date

from page_my_studies import render_my_studies
from page_submit_new_study import render_submit_new_study

st.set_page_config(page_title="IRB Form Helper", layout="wide")

PAGES = [
    "My Studies",
    "Form Finder",
    "Submit New Study",
    "Exempt Review Application",
    "Expedited Review Application",
    "Full Board Review Application",
]

if "page" not in st.session_state:
    st.session_state.page = "My Studies"

# persist recommendation/results. buttons keep working across reruns
if "last_recommendation" not in st.session_state:
    st.session_state.last_recommendation = None  # dict: {recommended, reason, answers, study_text}

# Exempt form answers live here
if "exempt_answers" not in st.session_state:
    st.session_state.exempt_answers = {}

# Exempt submit confirmation state
if "exempt_submit_confirm" not in st.session_state:
    st.session_state.exempt_submit_confirm = False
if "exempt_submitted" not in st.session_state:
    st.session_state.exempt_submitted = False


def go(page_name: str):
    st.session_state.page = page_name
    st.toast(f"Navigating to: {page_name}")
    st.rerun()


# ----------------------------
# decision-tree logic (rule-based)
# ----------------------------
def rule_based_recommendation(answers: dict) -> tuple[str, str]:
    """
    Implements the provided decision tree conservatively.
    Returns: (recommended_form, reasoning)
    recommended_form in {"Exempt","Expedited","Full","N/A"}
    """
    if answers["human_participants"] == "No":
        return ("N/A", "You indicated no human participants; IRB review may not be required (confirm with your IRB).")

    if answers["more_than_minimal_risk"] == "Yes":
        return ("Full", "You indicated more than minimal risk, which typically requires Full Board review.")

    # Full board triggers
    if answers["prisoners"] == "Yes":
        return ("Full", "Prisoners as participants typically requires Full Board review.")
    if answers["impaired_capacity"] == "Yes":
        return ("Full", "Significantly impaired decision-making capacity can require Full Board review.")
    if answers["fda_regulated"] == "Yes":
        return ("Full", "FDA-regulated activities often require Full Board review.")
    if answers["expedited_not_apply"] == "Yes":
        return ("Full", "You indicated expedited review categories don't apply; Full Board review may be needed.")

    # Exempt categories
    if answers["fits_exempt_cat_1_2_3"] == "Yes":
        return ("Exempt", "You indicated the study fits Exempt Categories 1, 2, or 3 (common in HSS/Education).")

    # Expedited categories
    if answers["fits_expedited_cat_6_or_7"] == "Yes":
        return (
            "Expedited",
            "You indicated the study fits common Expedited categories (e.g., recordings or interviews/focus groups) "
            "and no disqualifiers were selected."
        )

    # Unsure defaults
    return (
        "Expedited",
        "When unsure, using the Expedited form is often recommended because the IRB can escalate to Full Board if needed.",
    )


def form_title_to_page(form_key: str) -> str:
    return {
        "Exempt": "Exempt Review Application",
        "Expedited": "Expedited Review Application",
        "Full": "Full Board Review Application",
    }[form_key]


# ----------------------------
# Back button with confirmation
# ----------------------------
def back_with_confirmation():
    """
    Renders a Back button; if clicked, shows confirm/cancel.
    """
    confirm_key = f"confirm_back_{st.session_state.page}"
    if confirm_key not in st.session_state:
        st.session_state[confirm_key] = False

    col_a, _ = st.columns([1, 6])
    with col_a:
        if st.button("← Back", key=f"back_btn_{st.session_state.page}"):
            st.session_state[confirm_key] = True
            st.rerun()

    if st.session_state[confirm_key]:
        st.warning("Go back to the Form Finder? Any unsaved entries on this page may be lost.")
        c1, c2 = st.columns([1, 1])
        with c1:
            if st.button("Yes, go back", key=f"confirm_yes_{st.session_state.page}"):
                st.session_state[confirm_key] = False
                go("Form Finder")
        with c2:
            if st.button("Cancel", key=f"confirm_cancel_{st.session_state.page}"):
                st.session_state[confirm_key] = False
                st.rerun()


# ============================================================
# EXEMPT FORM
# ============================================================

TIPS = {
    # Section A
    "A1": "Use a clear, descriptive title that reflects your actual research activities. Avoid jargon. The title should make it clear this is HSS research, not biomedical.",
    "A2": "Select the appropriate category. If student research, a faculty advisor is mandatory in Section B. Undergraduate research often receives closer scrutiny for methodological rigor.",
    "A3": "Be accurate. External funding may require additional compliance (e.g., NIH requires registration on ClinicalTrials.gov even for non-clinical research). If unfunded, simply check \"Unfunded\" - this is common for HSS research.",
    "A4": "Be realistic. Start date should be AFTER expected IRB approval (typically 2-4 weeks for exempt review). Completion date should include time for data analysis and write-up. Timeline longer than 3 years may prompt questions about ongoing consent.",
    "A5": "Be specific: physical sites, online platforms, or participants’ chosen locations.",
    # Section B
    "B1": "Ensure human subjects training (CITI, NIH, or institutional equivalent) is current (typically valid 3 years). Include full contact information. If training is expired or missing, application will be returned.",
    "B2": "Required for student research. Advisor must have current training and commit to supervision.",
    "B3": "List everyone with participant contact or identifiable data access; each needs training.",
    "B4": "If YES, describe roles/training/supervision; clarify who handles identifiable data.",
    # Section C
    "C1": "Choose the exempt category carefully; most HSS fits Category 2. If unclear, may need Expedited.",
    "C2": "Explain how you meet ALL criteria for the category; be explicit about identifiability and risk.",
    "C3": "Check carefully. Prisoners/children outside categories/FDA activities can change review type.",
    # Section D
    "D1": "Plain language abstract: what, what participants do, time, and what you’ll learn (≤250 words).",
    "D2": "Show scholarly foundation and knowledge gap; not a fishing expedition.",
    "D3": "Specific, answerable questions indicate focused design.",
    "D4": "Name your framework/approach (e.g., grounded theory, ethnography) or explain analysis approach.",
    # Section E
    "E1": "Select best-fit approach; it should align with research questions. If other, describe clearly.",
    "E2": "Be specific: what happens, duration, number of sessions, setting, remote/in-person, opt-out.",
    "E3": "Check all methods; attach instruments/guides. Recording must be disclosed in consent.",
    "E4": "If emergent design, explain how you’ll keep consent current and stay within minimal risk.",
    # Section F
    "F1": "Define inclusion criteria; IRB evaluates match between recruitment and population and vulnerabilities.",
    "F2": "Provide realistic N; justify large or very small samples.",
    "F3": "Saturation is acceptable; provide a max N (e.g., up to 30).",
    "F4": "Describe specific recruitment methods and attach materials; explain snowball/cold-contact carefully.",
    "F5": "Each checked box requires protections in F6 (coercion, translation, assent, vulnerability).",
    "F6": "Describe concrete protections (alt assignments, third-party recruiter, translations, assent/consent).",
    "F7": "State amount/form/proration. Very large compensation can look coercive; be explicit.",
    # Section G
    "G1": "Match consent method to design; attach scripts/forms/info sheets as needed.",
    "G2": "Waiver requires specific criteria (minimal risk, no adverse rights/welfare impact, impracticable otherwise).",
    "G3": "If classroom research, opt-out without penalty is required; describe alternatives.",
    "G4": "For long-term work, explain process consent (check-ins, phase-by-phase consent).",
    # Section H
    "H1": "Be honest. Even minimal-risk HSS can include distress/time/confidentiality risks.",
    "H2": "Elaborate on checked risks realistically (not alarmist).",
    "H3": "List concrete strategies: skip/stop, privacy, encryption, limited access, de-identification.",
    "H4": "If sensitive topics, provide resources/referrals and include them in consent materials.",
    "H5": "Consider group/community/institution harms and mitigation.",
    "H6": "You must be able to confirm minimal risk for exempt status.",
    # Section I
    "I1": "Most HSS has no direct participant benefit; if claiming benefits, keep realistic/modest.",
    "I2": "Explain broader significance tied to your research questions (knowledge/policy/practice).",
    "I3": "If no direct benefits, consent should clearly state that.",
    # Section J
    "J1": "Anonymous vs confidential matters. Interviews are usually confidential (not anonymous).",
    "J2": "Be comprehensive about identifiers (names, recordings, affiliations, small-population demographics).",
    "J3": "Justify each identifier (scheduling, follow-up, transcription accuracy, context).",
    "J4": "Be specific about storage/access/pseudonyms/removing identifiers.",
    "J5": "State storage, transcription, and destruction timing for recordings.",
    "J6": "For focus groups, disclose the limit: cannot guarantee confidentiality.",
    "J7": "Disclose legal limits/mandatory reporting in consent if applicable.",
    "J8": "Specify retention length and destruction methods; indefinite retention needs justification.",
    "J9": "Some oral history allows being named; if YES, document preferences carefully.",
    # Section K
    "K1": "Describe your relationship to the site/participants (insider/outsider) and reflexive considerations.",
    "K2": "If power differential exists (students/employees), provide concrete steps to avoid coercion.",
    "K3": "For international/cross-cultural research, address cultural appropriateness and consultation.",
    "K4": "If deception/incomplete disclosure, justify necessity and provide debriefing plan.",
    "K5": "Explain reciprocity/community engagement where appropriate.",
    # Section L
    "L1": "If sharing de-identified data, confirm de-identification and any funder requirements.",
    "L2": "Check all dissemination routes; community reports can demonstrate reciprocity.",
    "L3": "If participants receive results, describe how (email summary, presentation, etc.).",
    # Section M
    "M": "Missing attachments are a top reason applications are returned. Attach consent, recruitment, instruments, training docs.",
    # Section N
    "N": "PI (and advisor if student research) must sign. Don’t begin until approval; amendments required for changes.",
}


def _inline_label_with_tip(label: str, tip: str | None, qid: str):
    """
    Renders a label row with an inline tip icon (popover) on the same line.
    """
    left, right = st.columns([24, 3], vertical_alignment="center")
    with left:
        st.markdown(label)
    with right:
        if tip and tip.strip():
            with st.popover("🔎", help="Show tip", use_container_width=True):
                st.markdown("**Tip**")
                st.write(tip)
        else:
            st.write("")


def _get_ans(qid: str, default=None):
    return st.session_state.exempt_answers.get(qid, default)


def _set_ans(qid: str, value):
    st.session_state.exempt_answers[qid] = value


def _passes_show_if(show_if: dict) -> bool:
    """
    show_if supports:
      - {"QID": "Value"} for single select/text/date equals
      - {"QID": {"contains": "Option"}} for multiselect contains
      - {"QID": {"in": [..]}} for "answer in list"
      - {"QID": {"any_selected": True}} for multiselect non-empty
    """
    if not show_if:
        return True

    for dep_qid, rule in show_if.items():
        dep_val = _get_ans(dep_qid)

        #  shorthand
        if isinstance(rule, str) or rule is None:
            if dep_val != rule:
                return False
            continue

        if isinstance(rule, dict):
            if "contains" in rule:
                needle = rule["contains"]
                if not isinstance(dep_val, list) or needle not in dep_val:
                    return False
            if "in" in rule:
                allowed = rule["in"]
                if dep_val not in allowed:
                    return False
            if "any_selected" in rule:
                if rule["any_selected"] is True:
                    if not isinstance(dep_val, list) or len(dep_val) == 0:
                        return False
        else:
            return False

    return True


def render_question(q: dict):
    """
    q fields:
      id, label, type in {"short","long","single","multi","date","group"}
      options (for single/multi)
      show_if (optional)
      tip_key (optional)
      help (optional)
    """
    qid = q["id"]
    if not _passes_show_if(q.get("show_if")):
        return

    qtype = q["type"]

    if qtype == "group":
        st.subheader(q["label"])
        if q.get("help"):
            st.caption(q["help"])
        return

    tip_key = q.get("tip_key", qid)
    tip_text = None if qid.startswith("B") else TIPS.get(tip_key, "")

    _inline_label_with_tip(q["label"], tip_text, qid)

    if qtype == "short":
        val = st.text_input(
            label="",
            value=_get_ans(qid, "") or "",
            help=q.get("help"),
            key=f"ex_{qid}",
            label_visibility="collapsed",
        )
        _set_ans(qid, val)

    elif qtype == "long":
        val = st.text_area(
            label="",
            value=_get_ans(qid, "") or "",
            help=q.get("help"),
            height=q.get("height", 140),
            key=f"ex_{qid}",
            label_visibility="collapsed",
        )
        _set_ans(qid, val)

    elif qtype == "date":
        default = _get_ans(qid)
        if not isinstance(default, date):
            default = q.get("default", None)
        val = st.date_input(
            label="",
            value=default,
            help=q.get("help"),
            key=f"ex_{qid}",
            label_visibility="collapsed",
        )
        _set_ans(qid, val)

    elif qtype == "single":
        options = q.get("options", [])
        current = _get_ans(qid, None)
        index = options.index(current) if current in options else 0
        val = st.radio(
            label="",
            options=options,
            index=index,
            help=q.get("help"),
            key=f"ex_{qid}",
            label_visibility="collapsed",
        )
        _set_ans(qid, val)

    elif qtype == "multi":
        options = q.get("options", [])
        current = _get_ans(qid, [])
        if not isinstance(current, list):
            current = []
        val = st.multiselect(
            label="",
            options=options,
            default=current,
            help=q.get("help"),
            key=f"ex_{qid}",
            label_visibility="collapsed",
        )
        _set_ans(qid, val)

    else:
        st.error(f"Unknown question type: {qtype} ({qid})")
        return


# --- exempt schema
EXEMPT_SCHEMA = [
    # SECTION A
    {"id": "SEC_A", "label": "SECTION A: BASIC PROJECT INFORMATION", "type": "group"},
    {"id": "A1", "label": "A1. Project Title:", "type": "short"},
    {"id": "A2", "label": "A2. Is this research being conducted as part of:", "type": "single",
     "options": ["Faculty research", "Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]},
    {"id": "A2_other", "label": "Other academic project:", "type": "short", "show_if": {"A2": "Other academic project"}},
    {"id": "A3", "label": "A3. Funding:", "type": "single",
     "options": ["Unfunded", "Internal institutional funds", "External grant"]},
    {"id": "A3_grant", "label": "External grant (agency and grant number):", "type": "short", "show_if": {"A3": "External grant"}},
    {"id": "A4_start", "label": "A4. Estimated timeline: Start date:", "type": "date", "default": date.today()},
    {"id": "A4_completion", "label": "A4. Estimated timeline: Completion date:", "type": "date"},
    {"id": "A5", "label": "A5. Location(s) where research will be conducted:", "type": "long", "height": 90},

    # SECTION B
    {"id": "SEC_B", "label": "SECTION B: RESEARCH TEAM", "type": "group",
     "help": "Ensure human subjects training is current (often valid ~3 years). Include full contact info."},

    {"id": "B1_name", "label": "B1. Principal Investigator/Researcher: Name", "type": "short"},
    {"id": "B1_title", "label": "B1. Title/Position", "type": "short"},
    {"id": "B1_dept", "label": "B1. Department", "type": "short"},
    {"id": "B1_email", "label": "B1. Email", "type": "short"},
    {"id": "B1_phone", "label": "B1. Phone", "type": "short"},
    {"id": "B1_training_date", "label": "B1. Human subjects training completion date", "type": "date"},

    {"id": "B2_group", "label": "B2. Faculty Advisor", "type": "group",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}},
     "help": ""},
    {"id": "B2_name", "label": "Faculty Advisor: Name", "type": "short",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}},
    {"id": "B2_title", "label": "Faculty Advisor: Title", "type": "short",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}},
    {"id": "B2_dept", "label": "Faculty Advisor: Department", "type": "short",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}},
    {"id": "B2_email", "label": "Faculty Advisor: Email", "type": "short",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}},
    {"id": "B2_commitment", "label": "Faculty Advisor: Statement of commitment to supervise", "type": "long", "height": 120,
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}},

    {"id": "B3", "label": "B3. Other research team members (if any): List names, roles, and training completion dates", "type": "long", "height": 120},
    {"id": "B4", "label": "B4. Will research assistants interact with participants or have access to identifiable data?", "type": "single",
     "options": ["No", "Yes"]},
    {"id": "B4_yes_details", "label": "If YES: Describe research assistant roles and training/supervision", "type": "long", "height": 120,
     "show_if": {"B4": "Yes"}},

    # SECTION C
    {"id": "SEC_C", "label": "SECTION C: EXEMPT CATEGORY DETERMINATION", "type": "group"},
    {"id": "C1", "label": "C1. Which exempt category does this research fall under? (Check one)", "type": "single",
     "options": [
         "Category 1: Educational settings, normal educational practices",
         "Category 2: Educational tests/surveys/interviews/observation of public behavior (with protections)",
         "Category 3: Benign behavioral interventions with adults (with protections)",
         "Other/Unsure"
     ], "tip_key": "C1"},
    {"id": "C2", "label": "C2. Explain why your research qualifies for this exempt category:", "type": "long", "height": 160, "tip_key": "C2"},
    {"id": "C3", "label": "C3. Confirm your research does NOT involve (check all that apply):", "type": "multi",
     "options": [
         "Prisoners as participants",
         "FDA-regulated activities",
         "Children (except as permitted under Categories 1 & 2)"
     ], "tip_key": "C3",
     "help": "If any are selected, exempt review may not apply."},

    # SECTION D
    {"id": "SEC_D", "label": "SECTION D: PROJECT SUMMARY AND RATIONALE", "type": "group"},
    {"id": "D1", "label": "D1. Brief abstract (250 words max):", "type": "long", "height": 180, "tip_key": "D1"},
    {"id": "D2", "label": "D2. Scholarly rationale (brief literature review / significance):", "type": "long", "height": 160, "tip_key": "D2"},
    {"id": "D3", "label": "D3. Research questions or objectives:", "type": "long", "height": 140, "tip_key": "D3"},
    {"id": "D4", "label": "D4. Disciplinary/theoretical framework:", "type": "short", "tip_key": "D4"},

    # SECTION E
    {"id": "SEC_E", "label": "SECTION E: METHODOLOGY", "type": "group"},
    {"id": "E1", "label": "E1. Research approach (check primary approach):", "type": "single",
     "options": [
         "Qualitative",
         "Quantitative",
         "Mixed methods",
         "Ethnography",
         "Case study",
         "Grounded theory",
         "Phenomenology",
         "Survey research",
         "Oral history",
         "Other"
     ], "tip_key": "E1"},
    {"id": "E1_other", "label": "If Other: describe approach", "type": "short", "show_if": {"E1": "Other"}, "tip_key": "E1"},
    {"id": "E2_activities", "label": "E2. Describe what participants will be asked to do (activities/procedures):", "type": "long", "height": 170, "tip_key": "E2"},
    {"id": "E2_time", "label": "E2. Time commitment per participant:", "type": "short", "tip_key": "E2"},
    {"id": "E2_interactions", "label": "E2. Number of interactions/sessions:", "type": "short", "tip_key": "E2"},
    {"id": "E2_setting", "label": "E2. Setting/location (remote/in-person; where):", "type": "short", "tip_key": "E2"},
    {"id": "E3", "label": "E3. Data collection methods (check all that apply):", "type": "multi",
     "options": [
         "Surveys/questionnaires",
         "Interviews (individual)",
         "Focus groups/group interviews)",
         "Observation of public behavior",
         "Observation in non-public settings",
         "Educational tests/assessments",
         "Existing records/documents",
         "Audio recording",
         "Video recording",
         "Photographs/images",
         "Digital trace/social media content",
         "Other"
     ], "tip_key": "E3"},
    {"id": "E3_other", "label": "If Other: specify data collection method", "type": "short", "show_if": {"E3": {"contains": "Other"}}, "tip_key": "E3"},
    {"id": "E4", "label": "E4. For qualitative/emergent designs: explain how the design may evolve and how you will manage consent:", "type": "long", "height": 160,
     "show_if": {"E1": {"in": ["Qualitative", "Ethnography", "Grounded theory"]}}, "tip_key": "E4"},

    # SECTION F
    {"id": "SEC_F", "label": "SECTION F: PARTICIPANTS", "type": "group"},
    {"id": "F1", "label": "F1. Who will you study? (Describe the population):", "type": "long", "height": 140, "tip_key": "F1"},
    {"id": "F2", "label": "F2. Approximate number of participants:", "type": "short", "tip_key": "F2"},
    {"id": "F3", "label": "F3. Predetermined sample size or sampling until saturation/redundancy?", "type": "single",
     "options": ["Predetermined sample size", "Sampling until saturation/redundancy", "Not applicable"], "tip_key": "F3"},
    {"id": "F4", "label": "F4. How will you recruit participants?", "type": "long", "height": 140, "tip_key": "F4"},
    {"id": "F5", "label": "F5. Will any participants be from these populations? (check all that apply):", "type": "multi",
     "options": [
         "Students in your own class",
         "Employees you supervise / workplace subordinates",
         "Children / minors under 18",
         "Non-English speakers",
         "People with impaired decision-making capacity",
         "Prisoners or involuntarily confined individuals",
         "Other potentially vulnerable population",
         "None of the above"
     ], "tip_key": "F5"},
    {"id": "F5_languages", "label": "If Non-English speakers: which languages?", "type": "short",
     "show_if": {"F5": {"contains": "Non-English speakers"}}, "tip_key": "F5"},
    {"id": "F6", "label": "F6. If any boxes checked above: steps to avoid coercion and ensure protections:", "type": "long", "height": 160,
     "show_if": {"F5": {"any_selected": True}}, "tip_key": "F6"},
    {"id": "F7", "label": "F7. Compensation:", "type": "single",
     "options": ["No", "Yes"], "tip_key": "F7"},
    {"id": "F7_details", "label": "If YES: Describe amount, form, and whether prorated if participant withdraws:", "type": "long", "height": 120,
     "show_if": {"F7": "Yes"}, "tip_key": "F7"},

    # SECTION G
    {"id": "SEC_G", "label": "SECTION G: INFORMED CONSENT OR WAIVER", "type": "group"},
    {"id": "G1", "label": "G1. How will you obtain consent? (Check one):", "type": "single",
     "options": [
         "Signed written consent",
         "Verbal consent (scripted)",
         "Information sheet / implied consent (e.g., anonymous online survey)",
         "Request waiver of consent",
         "Request waiver of documentation of consent"
     ], "tip_key": "G1"},
    {"id": "G2_check", "label": "G2. If requesting waiver of consent or documentation: which criteria apply? (check all that apply):", "type": "multi",
     "options": [
         "Minimal risk",
         "Waiver will not adversely affect rights/welfare",
         "Research impracticable without waiver"
     ], "show_if": {"G1": {"in": ["Request waiver of consent", "Request waiver of documentation of consent"]}}, "tip_key": "G2"},
    {"id": "G2_explain", "label": "G2. Explain why waiver is appropriate:", "type": "long", "height": 160,
     "show_if": {"G1": {"in": ["Request waiver of consent", "Request waiver of documentation of consent"]}}, "tip_key": "G2"},
    {"id": "G3", "label": "G3. For educational settings: will students be informed they can opt out without penalty?", "type": "single",
     "options": ["Not applicable", "Yes", "No"], "tip_key": "G3"},
    {"id": "G4", "label": "G4. Ongoing/process consent for long-term projects: how will you maintain ongoing consent?", "type": "long", "height": 140,
     "tip_key": "G4"},

    # SECTION H
    {"id": "SEC_H", "label": "SECTION H: RISKS AND RISK MINIMIZATION", "type": "group"},
    {"id": "H1", "label": "H1. Potential risks to participants (check all that apply):", "type": "multi",
     "options": [
         "No risks beyond everyday life",
         "Emotional discomfort or distress",
         "Social/reputational risk",
         "Legal risk",
         "Economic/employment risk",
         "Loss of privacy/confidentiality breach",
         "Time burden/inconvenience",
         "Other"
     ], "tip_key": "H1"},
    {"id": "H1_other", "label": "If Other: specify", "type": "short", "show_if": {"H1": {"contains": "Other"}}, "tip_key": "H1"},
    {"id": "H2", "label": "H2. Describe any risks in detail:", "type": "long", "height": 160,
     "show_if": {"H1": {"any_selected": True}}, "tip_key": "H2"},
    {"id": "H3", "label": "H3. How will you minimize risks?", "type": "long", "height": 160, "tip_key": "H3"},
    {"id": "H4", "label": "H4. If discussing sensitive topics: what resources/referrals will you provide?", "type": "long", "height": 140, "tip_key": "H4"},
    {"id": "H5", "label": "H5. Are there risks to communities, groups, or institutions? If yes, describe and mitigate:", "type": "long", "height": 140, "tip_key": "H5"},
    {"id": "H6", "label": "H6. Confirm: Risks are minimal (required for exempt status)", "type": "single",
     "options": ["Confirmed", "Cannot confirm"], "tip_key": "H6"},

    # SECTION I
    {"id": "SEC_I", "label": "SECTION I: BENEFITS", "type": "group"},
    {"id": "I1", "label": "I1. Direct benefits to participants:", "type": "single",
     "options": ["None expected", "Possible benefits"], "tip_key": "I1"},
    {"id": "I1_describe", "label": "If possible benefits: describe:", "type": "long", "height": 120, "show_if": {"I1": "Possible benefits"}, "tip_key": "I1"},
    {"id": "I2", "label": "I2. Benefits to society/field of study:", "type": "long", "height": 140, "tip_key": "I2"},
    {"id": "I3", "label": "I3. If no direct benefits: will you clearly communicate this to participants?", "type": "single",
     "options": ["Not applicable", "Yes", "No"], "tip_key": "I3"},

    # SECTION J
    {"id": "SEC_J", "label": "SECTION J: PRIVACY AND CONFIDENTIALITY", "type": "group"},
    {"id": "J1", "label": "J1. Will you collect identifiable information?", "type": "single",
     "options": ["No (anonymous / no identifiers collected)", "Yes (confidential; identifiers collected)"], "tip_key": "J1"},
    {"id": "J2", "label": "J2. If collecting identifiable information: which identifiers? (check all that apply):", "type": "multi",
     "options": [
         "Names",
         "Email addresses / phone numbers",
         "Audio recordings (voice identifiable)",
         "Video recordings (face identifiable)",
         "Photographs/images that identify",
         "Institutional affiliation",
         "Demographic details that could identify in a small population",
         "Other"
     ], "show_if": {"J1": "Yes (confidential; identifiers collected)"}, "tip_key": "J2"},
    {"id": "J2_other", "label": "If Other identifier: specify", "type": "short",
     "show_if": {"J2": {"contains": "Other"}}, "tip_key": "J2"},
    {"id": "J3", "label": "J3. Why are identifiers necessary?", "type": "long", "height": 140,
     "show_if": {"J1": "Yes (confidential; identifiers collected)"}, "tip_key": "J3"},
    {"id": "J4_storage", "label": "J4. How will you protect confidentiality? (storage/encryption/where kept)", "type": "long", "height": 140,
     "show_if": {"J1": "Yes (confidential; identifiers collected)"}, "tip_key": "J4"},
    {"id": "J4_access", "label": "J4. Who will have access to identifiable data?", "type": "long", "height": 100,
     "show_if": {"J1": "Yes (confidential; identifiers collected)"}, "tip_key": "J4"},
    {"id": "J4_pseudonyms", "label": "J4. Will you use pseudonyms in notes/publications?", "type": "single",
     "options": ["Yes", "No"], "show_if": {"J1": "Yes (confidential; identifiers collected)"}, "tip_key": "J4"},
    {"id": "J4_codes", "label": "J4. Will you use code numbers / separate key file?", "type": "single",
     "options": ["Yes", "No"], "show_if": {"J1": "Yes (confidential; identifiers collected)"}, "tip_key": "J4"},
    {"id": "J5", "label": "J5. Audio/video recordings: storage, transcription process, and destruction timing:", "type": "long", "height": 160,
     "show_if": {"E3": {"contains": "Audio recording"}}, "tip_key": "J5"},
    {"id": "J5_destroy_date", "label": "J5. When will recordings be destroyed? (date)", "type": "date",
     "show_if": {"E3": {"contains": "Audio recording"}}, "tip_key": "J5"},
    {"id": "J6", "label": "J6. For focus groups: how will you address limits to confidentiality you cannot guarantee?", "type": "long", "height": 140,
     "show_if": {"E3": {"contains": "Focus groups/group interviews"}}, "tip_key": "J6"},
    {"id": "J7", "label": "J7. Are there legal limits to confidentiality (mandatory reporting, threats of harm, etc.)?", "type": "single",
     "options": ["No", "Yes"], "tip_key": "J7"},
    {"id": "J7_details", "label": "If YES: explain what must be reported and how you will disclose this to participants:", "type": "long", "height": 140,
     "show_if": {"J7": "Yes"}, "tip_key": "J7"},
    {"id": "J8", "label": "J8. Data retention and destruction (how long retained; how/when destroyed):", "type": "long", "height": 140, "tip_key": "J8"},
    {"id": "J9", "label": "J9. Will participants have the option to be identified (named) rather than confidential?", "type": "single",
     "options": ["No", "Yes"], "tip_key": "J9"},
    {"id": "J9_details", "label": "If YES: explain how you will document participant preference and obtain this choice:", "type": "long", "height": 140,
     "show_if": {"J9": "Yes"}, "tip_key": "J9"},

    # SECTION K
    {"id": "SEC_K", "label": "SECTION K: RESEARCHER POSITIONALITY & SPECIAL CONSIDERATIONS", "type": "group"},
    {"id": "K1", "label": "K1. Researcher positionality (relationship to site/participants):", "type": "long", "height": 140, "tip_key": "K1"},
    {"id": "K2", "label": "K2. If research in your own community/institution/classroom: how will you address power dynamics?", "type": "long", "height": 140, "tip_key": "K2"},
    {"id": "K3", "label": "K3. If international/cross-cultural research: cultural considerations and consultation:", "type": "long", "height": 140, "tip_key": "K3"},
    {"id": "K4", "label": "K4. If deception/incomplete disclosure: what is withheld/why; debriefing plan; risks:", "type": "long", "height": 160, "tip_key": "K4"},
    {"id": "K5", "label": "K5. Community engagement/reciprocity:", "type": "long", "height": 140, "tip_key": "K5"},

    # SECTION L
    {"id": "SEC_L", "label": "SECTION L: DATA SHARING AND DISSEMINATION", "type": "group"},
    {"id": "L1", "label": "L1. Will you share de-identified data with other researchers?", "type": "single",
     "options": ["No", "Yes"], "tip_key": "L1"},
    {"id": "L2", "label": "L2. How will you disseminate findings? (check all that apply):", "type": "multi",
     "options": [
         "Academic publications",
         "Conference presentations",
         "Thesis/dissertation",
         "Reports to community partners/participants",
         "Policy brief / practitioner materials",
         "Public talks/workshops",
         "Other"
     ], "tip_key": "L2"},
    {"id": "L2_other", "label": "If Other dissemination: specify", "type": "short", "show_if": {"L2": {"contains": "Other"}}, "tip_key": "L2"},
    {"id": "L3", "label": "L3. Will participants receive results or findings?", "type": "single",
     "options": ["No", "Yes"], "tip_key": "L3"},
    {"id": "L3_details", "label": "If YES: describe how/when participants will receive findings:", "type": "long", "height": 120,
     "show_if": {"L3": "Yes"}, "tip_key": "L3"},

    # SECTION M (attachments)
    {"id": "SEC_M", "label": "SECTION M: ATTACHMENTS", "type": "group"},
    {"id": "M_note", "label": "Required attachments: list what you will attach in the final submission.", "type": "group",
     "help": "In a later version, these can be file uploads. For now, use the fields below."},
    {"id": "M_consent", "label": "Attachments: Consent form / information sheet / consent script (describe)", "type": "long", "height": 90, "tip_key": "M"},
    {"id": "M_recruit", "label": "Attachments: Recruitment materials (describe)", "type": "long", "height": 90, "tip_key": "M"},
    {"id": "M_instruments", "label": "Attachments: Interview guide / survey / protocol (describe)", "type": "long", "height": 90, "tip_key": "M"},
    {"id": "M_training", "label": "Attachments: Training certificates for PI and advisor (describe)", "type": "long", "height": 90, "tip_key": "M"},

    # SECTION N (assurance)
    {"id": "SEC_N", "label": "SECTION N: PRINCIPAL INVESTIGATOR ASSURANCE", "type": "group"},
    {"id": "N_attest", "label": "Assurance: I certify that the above information is accurate and I will comply with IRB requirements.", "type": "single",
     "options": ["Not confirmed", "Confirmed"], "tip_key": "N"},
    {"id": "N_pi_sig", "label": "Principal Investigator Signature (typed name):", "type": "short", "tip_key": "N"},
    {"id": "N_pi_date", "label": "Date:", "type": "date", "tip_key": "N"},
    {"id": "N_pi_print", "label": "Printed Name:", "type": "short", "tip_key": "N"},
    {"id": "N_adv_sig", "label": "Faculty Advisor Signature (if student research):", "type": "short",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}, "tip_key": "N"},
    {"id": "N_adv_date", "label": "Faculty Advisor Date:", "type": "date",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}, "tip_key": "N"},
    {"id": "N_adv_print", "label": "Faculty Advisor Printed Name:", "type": "short",
     "show_if": {"A2": {"in": ["Doctoral dissertation", "Master's thesis", "Undergraduate honors thesis", "Other academic project"]}}, "tip_key": "N"},
]


def render_exempt_form():
    back_with_confirmation()

    st.title("EXEMPT REVIEW IRB APPLICATION")
    st.caption(
        "This streamlined form is designed for minimal risk research in humanities, social sciences, and education "
        "that qualifies for exempt review under 45 CFR 46.104."
    )

    st.divider()

    # (REMOVED) progress bar

    # Render schema
    for q in EXEMPT_SCHEMA:
        render_question(q)
        if q["type"] != "group":
            st.write("")

    st.divider()

    c1, c2, c3 = st.columns([1, 1, 1])

    with c1:
        if st.button("Save", key="exempt_save"):
            st.success("Saved.")

    with c2:
        if st.button("Preview Answers (dev)", key="exempt_preview_btn"):
            st.session_state.exempt_preview = not st.session_state.get("exempt_preview", False)

    with c3:
        # Submit flow with confirmation
        if not st.session_state.exempt_submitted:
            if not st.session_state.exempt_submit_confirm:
                if st.button("Submit", key="exempt_submit"):
                    st.session_state.exempt_submit_confirm = True
                    st.rerun()
            else:
                st.warning("Submit this Exempt application?")
                y, n = st.columns(2)
                with y:
                    if st.button("Yes, submit", key="exempt_submit_yes"):
                        st.session_state.exempt_submit_confirm = False
                        st.session_state.exempt_submitted = True
                        st.balloons()
                        st.success("Submitted!")
                        st.rerun()
                with n:
                    if st.button("Cancel", key="exempt_submit_cancel"):
                        st.session_state.exempt_submit_confirm = False
                        st.rerun()
        else:
            st.success("Submitted")

    if st.session_state.get("exempt_preview", False):
        with st.expander("Exempt answers JSON (dev)", expanded=True):
            st.json(st.session_state.exempt_answers)


# ============================================================
# YOUR ORIGINAL SECTION A (keep for expedited/full unchanged)
# ============================================================
def render_section_a(app_title: str):
    back_with_confirmation()

    st.title(app_title)
    st.caption("This streamlined form is designed for minimal risk research in humanities, social sciences, and education.")
    st.divider()

    st.header("SECTION A: BASIC PROJECT INFORMATION")

    a1_project_title = st.text_input("A1. Project Title:")

    a2_research_type = st.radio(
        "A2. Is this research being conducted as part of:",
        options=[
            "Faculty research",
            "Doctoral dissertation",
            "Master's thesis",
            "Undergraduate honors thesis",
            "Other academic project",
        ],
    )
    a2_other = ""
    if a2_research_type == "Other academic project":
        a2_other = st.text_input("Other academic project:")

    a3_funding = st.radio(
        "A3. Funding:",
        options=["Unfunded", "Internal institutional funds", "External grant (agency and grant number)"],
    )
    a3_grant = ""
    if a3_funding.startswith("External grant"):
        a3_grant = st.text_input("External grant (agency and grant number):")

    st.subheader("A4. Estimated timeline:")
    c1, c2 = st.columns(2)
    with c1:
        a4_start = st.date_input("Start date:", value=date.today())
    with c2:
        a4_completion = st.date_input("Completion date:")

    a5_locations = st.text_area("A5. Location(s) where research will be conducted:")

    st.divider()
    if st.button("Save Section A", key=f"save_{app_title}"):
        st.success("Section A saved.")

    with st.expander("Preview values (dev)"):
        st.write(
            {
                "A1": a1_project_title,
                "A2": a2_research_type,
                "A2_other": a2_other,
                "A3": a3_funding,
                "A3_grant": a3_grant,
                "A4_start": a4_start,
                "A4_completion": a4_completion,
                "A5": a5_locations,
            }
        )


# ----------------------------
# Page: Form Finder
# ----------------------------
def render_form_finder():
    st.title("GUIDE TO IRB APPLICATION FORMS")
    st.caption("For Humanities, Social Sciences, and Education Research")

    st.subheader("Overview")
    st.write(
        "This guidance document helps researchers determine which IRB application form to use. "
        "These forms have been redesigned for interpretive, qualitative, and social research—"
        "eliminating irrelevant biomedical content while addressing ethical issues that matter in these fields."
    )

    st.subheader("THREE FORMS AVAILABLE")
    st.markdown(
        "- **Form 1: EXEMPT REVIEW APPLICATION** — For minimal risk research that qualifies for exemption\n"
        "- **Form 2: EXPEDITED REVIEW APPLICATION** — For minimal risk research requiring expedited review\n"
        "- **Form 3: FULL BOARD REVIEW APPLICATION** — For research with greater than minimal risk or requiring convened board review"
    )

    st.divider()
    st.header("DECISION TREE: WHICH FORM SHOULD I USE?")

    # Collect answers in a form (submission updates session_state)
    with st.form("decision_tree"):
        st.subheader("START HERE:")

        q1 = st.radio("Question 1: Does your research involve human participants?", ["Yes", "No"], index=0)

        q2 = st.radio(
            "Question 2: Does your research involve more than minimal risk?",
            ["No", "Yes"],
            index=0,
            help=(
                "Minimal risk means: the probability and magnitude of harm or discomfort anticipated are not "
                "greater than those ordinarily encountered in daily life or during routine exams/tests."
            ),
        )

        st.caption("Question 3: Does your research involve any of the following?")
        q3_prisoners = st.radio("• Prisoners as participants", ["No", "Yes"], index=0)
        q3_impaired = st.radio(
            "• Significantly impaired decision-making capacity requiring full board review", ["No", "Yes"], index=0
        )
        q3_fda = st.radio("• FDA-regulated activities (rare in HSS research)", ["No", "Yes"], index=0)
        q3_expedited_na = st.radio("• Research where expedited review categories don't apply", ["No", "Yes"], index=0)

        q4 = st.radio(
            "Question 4: Does your research fit one of these EXEMPT categories (Categories 1, 2, or 3)?",
            ["Unsure", "No", "Yes"],
            index=0,
        )

        q5 = st.radio(
            "Question 5: Does your research fit EXPEDITED review categories (common 6 or 7 for HSS research)?",
            ["Unsure", "No", "Yes"],
            index=0,
            help=(
                "Category 6: voice/video/digital/image recordings made for research purposes.\n"
                "Category 7: research on characteristics/behavior (surveys, interviews, oral history, focus groups, etc.) "
                "where it does NOT involve prisoners, non-exempt child research, or higher-risk sensitive topics."
            ),
        )

        study_text = st.text_area(
            "Optional: Brief study description (for your records / future AI reasoning):",
            height=140,
            placeholder="Describe participants, procedures, data, and any sensitive topics…",
        )

        submitted = st.form_submit_button("Recommend a Form")

    # If submitted, compute + persist. If not, keep showing last result (if any).
    if submitted:
        answers = {
            "human_participants": q1,
            "more_than_minimal_risk": q2,
            "prisoners": q3_prisoners,
            "impaired_capacity": q3_impaired,
            "fda_regulated": q3_fda,
            "expedited_not_apply": q3_expedited_na,
            "fits_exempt_cat_1_2_3": "Yes" if q4 == "Yes" else ("No" if q4 == "No" else "Unsure"),
            "fits_expedited_cat_6_or_7": "Yes" if q5 == "Yes" else ("No" if q5 == "No" else "Unsure"),
        }
        rec_form, rec_reason = rule_based_recommendation(answers)

        st.session_state.last_recommendation = {
            "recommended": rec_form,
            "reason": rec_reason,
            "answers": answers,
            "study_text": study_text,
        }

    # Render recommendation block if we have one saved
    if st.session_state.last_recommendation is None:
        return

    rec_form = st.session_state.last_recommendation["recommended"]
    rec_reason = st.session_state.last_recommendation["reason"]

    st.divider()
    st.subheader("Recommendation")

    recommended = None
    if rec_form == "N/A":
        st.warning(rec_reason)
        st.write("You can still open any form below if you want:")
    else:
        st.success(f"Most recommended: **{rec_form} Review Application**")
        st.write(rec_reason)
        recommended = rec_form

    all_forms = ["Exempt", "Expedited", "Full"]
    ordered = [recommended] + [f for f in all_forms if f != recommended] if recommended in all_forms else all_forms

    st.subheader("Open a form")
    cols = st.columns(3)

    # Stable keys so buttons work across reruns
    for i, form_key in enumerate([f for f in ordered if f is not None]):
        page_name = form_title_to_page(form_key)
        with cols[i]:
            if form_key == recommended:
                st.markdown("**Recommended**")
            if st.button(
                f"Open {form_key} Form",
                use_container_width=True,
                key=f"open_{form_key}",
            ):
                go(page_name)


# Render current page
page = st.session_state.page

if page == "My Studies":
    render_my_studies(go)
elif page == "Submit New Study":
    render_submit_new_study(go, back_with_confirmation)
elif page == "Form Finder":
    render_form_finder()
elif page == "Exempt Review Application":
    render_exempt_form()
elif page == "Expedited Review Application":
    render_section_a("EXPEDITED REVIEW IRB APPLICATION")
elif page == "Full Board Review Application":
    render_section_a("FULL BOARD REVIEW IRB APPLICATION")
else:
    st.session_state.page = "My Studies"
    st.rerun()
