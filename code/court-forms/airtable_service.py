"""
Airtable Service — Fetches records, resolves links, applies crossover cascade.
Handles all data orchestration for both State A and State B court forms.
"""

import requests
import json
import os
import logging
from datetime import datetime, date

logger = logging.getLogger(__name__)

# ============================================================
# TABLE CONFIGURATION
# ============================================================

CASES_TABLE = "tbl_REDACTED_01"
CONTACTS_TABLE = "tbl_REDACTED_02"

# Form table IDs and their link field configurations
FORM_TABLES = {
    # State A forms
    "property":       {"table_id": "tbl_REDACTED_03", "case_field": "Case", "contacts": {"contact": "Contact"}, "attachment_fields": ["Generated PDF"], "is_client_form": True},
    "parenting":      {"table_id": "tbl_REDACTED_04", "case_field": "Case", "contacts": {"contact": "Mother Contact", "respondent": "Father Contact"}, "attachment_fields": ["Generated PDF - Part A", "Generated PDF - Part B"], "is_client_form": True},
    "dissolution":    {"table_id": "tbl_REDACTED_05", "case_field": "Case", "contacts": {"contact": "Petitioner Contact", "respondent": "Respondent Contact"}, "attachment_fields": ["Generated PDF - Judgment", "Generated PDF - Certificate", "Generated PDF - Affidavit"], "is_client_form": False},
    "income_wh":      {"table_id": "tbl_REDACTED_06", "case_field": "Case", "contacts": {"contact": "Petitioner Contact", "respondent": "Respondent Contact"}, "attachment_fields": ["Generated PDF"], "is_client_form": False},
    "doc_exchange":   {"table_id": "tbl_REDACTED_07", "case_field": "Case", "contacts": {"contact": "Contact"}, "attachment_fields": ["Generated PDF"], "is_client_form": False},
    "income_expenses":{"table_id": "tbl_REDACTED_08", "case_field": "Case", "contacts": {"contact": "Contact"}, "attachment_fields": ["Generated PDF"], "is_client_form": True},
    # State B forms
    "state_b_joint_dissolution":   {"table_id": "tbl_REDACTED_09", "case_field": "Case", "contacts": {"contact": "Petitioner", "respondent": "Respondent"}, "attachment_fields": ["Generated PDF"]},
    "state_b_child_support":       {"table_id": "tbl_REDACTED_10", "case_field": "Case", "contacts": {"contact": "Obligor", "respondent": "Obligee"}, "attachment_fields": ["Generated PDF"]},
    "state_b_cert_dissolution":    {"table_id": "tbl_REDACTED_11", "case_field": "Case", "contacts": {"contact": "Party A", "respondent": "Party B"}, "attachment_fields": ["Generated PDF"]},
    "state_b_cert_adoption":       {"table_id": "tbl_REDACTED_12", "case_field": "Case", "contacts": {"contact": "Adoptee", "respondent": "Adoptive Parent 1"}, "attachment_fields": ["Generated PDF"]},
    "state_b_cert_service":        {"table_id": "tbl_REDACTED_13", "case_field": "Case", "contacts": {"contact": "Sender"}, "attachment_fields": ["Generated PDF"]},
    "state_b_invalidity":          {"table_id": "tbl_REDACTED_14", "case_field": "Case", "contacts": {"contact": "Petitioner", "respondent": "Respondent"}, "attachment_fields": ["Generated PDF"]},
    "state_b_nonparent_visitation": {"table_id": "tbl_REDACTED_15", "case_field": "Case", "contacts": {"contact": "Petitioner", "respondent": "Respondent"}, "attachment_fields": ["Generated PDF"]},
}

# State A Client form tables (for crossover data cascade)
STATE_A_CLIENT_TABLES = {
    "dissolution_intake": {"table_id": "tbl_REDACTED_16", "case_link_field": "Linked Case"},
    "income_expenses":    {"table_id": "tbl_REDACTED_08", "case_link_field": "Case"},
    "property_statement": {"table_id": "tbl_REDACTED_03", "case_link_field": "Case"},
    "parenting_plan":     {"table_id": "tbl_REDACTED_04", "case_link_field": "Case"},
}

# State B intake table mapping (which intake table feeds which court form)
STATE_B_INTAKE_MAP = {
    "state_b_joint_dissolution":   {"intake_table_id": "tbl_REDACTED_17", "case_link_on_case": "Domestic Intake"},
    "state_b_cert_dissolution":    {"intake_table_id": "tbl_REDACTED_17", "case_link_on_case": "Domestic Intake"},
    "state_b_invalidity":          {"intake_table_id": "tbl_REDACTED_17", "case_link_on_case": "Domestic Intake"},
    "state_b_child_support":       {"intake_table_id": "tbl_REDACTED_18", "case_link_on_case": "Child Support Intake"},
    "state_b_cert_adoption":       {"intake_table_id": "tbl_REDACTED_19", "case_link_on_case": "Adult Adoption Intake"},
    "state_b_nonparent_visitation": {"intake_table_id": "tbl_REDACTED_20", "case_link_on_case": "Minor Guardianship Intake"},
    # state_b_cert_service uses Contacts only, no intake table
}


class AirtableService:
    def __init__(self, api_key, base_id):
        self.api_key = api_key
        self.base_id = base_id
        self.base_url = f"https://api.airtable.com/v0/{base_id}"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }

    def _get(self, url, params=None):
        resp = requests.get(url, headers=self.headers, params=params)
        resp.raise_for_status()
        return resp.json()

    def _patch(self, url, data):
        resp = requests.patch(url, headers=self.headers, json=data)
        resp.raise_for_status()
        return resp.json()

    def fetch_record(self, table_id, record_id):
        """Fetch a single record by ID."""
        url = f"{self.base_url}/{table_id}/{record_id}"
        data = self._get(url)
        return data.get("fields", {})

    def search_records(self, table_id, formula, max_records=1):
        """Search for records using a filterByFormula."""
        url = f"{self.base_url}/{table_id}"
        params = {"filterByFormula": formula, "maxRecords": max_records}
        data = self._get(url, params=params)
        records = data.get("records", [])
        if records:
            return records[0].get("fields", {})
        return None

    def get_first_linked_id(self, fields, field_name):
        """Extract first record ID from a link field."""
        val = fields.get(field_name, [])
        if isinstance(val, list) and len(val) > 0:
            return val[0]
        return None

    # ============================================================
    # MAIN ORCHESTRATION
    # ============================================================

    def fetch_complete_form_data(self, table_key, record_id):
        """
        Fetch all data needed to generate a form:
        1. The form record itself
        2. Linked Case record
        3. Linked Contact records
        4. Crossover data (client forms for State A attorney forms, intake for State B)
        Returns structured data ready for the auto-fill scripts.
        """
        config = FORM_TABLES.get(table_key)
        if not config:
            raise ValueError(f"Unknown table_key: {table_key}")

        is_state_b = table_key.startswith("state_b_")

        # Step 1: Fetch form record
        logger.info(f"Fetching form record: {config['table_id']}/{record_id}")
        record_fields = self.fetch_record(config["table_id"], record_id)
        original_fields = dict(record_fields)  # Keep copy for status update

        # Step 2: Fetch linked Case
        case_id = self.get_first_linked_id(record_fields, config["case_field"])
        case_data = {}
        if case_id:
            logger.info(f"Fetching case: {case_id}")
            case_data = self.fetch_record(CASES_TABLE, case_id)
        else:
            logger.warning("No linked Case found")

        # Step 3: Fetch linked Contacts
        contact_data = {}
        resp_data = {}
        contact_config = config.get("contacts", {})

        primary_field = contact_config.get("contact")
        if primary_field:
            contact_id = self.get_first_linked_id(record_fields, primary_field)
            if contact_id:
                logger.info(f"Fetching primary contact: {contact_id}")
                contact_data = self.fetch_record(CONTACTS_TABLE, contact_id)

        resp_field = contact_config.get("respondent")
        if resp_field:
            resp_id = self.get_first_linked_id(record_fields, resp_field)
            if resp_id:
                logger.info(f"Fetching respondent contact: {resp_id}")
                resp_data = self.fetch_record(CONTACTS_TABLE, resp_id)

        # Fetch additional contacts for specific State B forms
        extra_contacts = {}
        if table_key == "state_b_child_support":
            for child_n in range(1, 6):
                child_field = f"Child {child_n}"
                child_id = self.get_first_linked_id(record_fields, child_field)
                if child_id:
                    extra_contacts[f"child_{child_n}"] = self.fetch_record(CONTACTS_TABLE, child_id)
        elif table_key == "state_b_cert_adoption":
            p2_id = self.get_first_linked_id(record_fields, "Adoptive Parent 2")
            if p2_id:
                extra_contacts["parent_2"] = self.fetch_record(CONTACTS_TABLE, p2_id)

        # Step 4: Crossover data
        if is_state_b:
            # State B crossover: fetch intake records
            self._apply_state_b_crossover(table_key, record_fields, case_data, case_id)
        elif not config.get("is_client_form", True):
            # State A attorney form: fetch client form data for cascade
            self._apply_state_a_crossover(table_key, record_fields, case_id)

        # Build party names for case_data
        self._set_party_names(table_key, case_data, contact_data, resp_data)

        # Build return data
        if is_state_b:
            flat_data = self._build_state_b_flat_data(
                table_key, record_fields, case_data, contact_data, resp_data, extra_contacts
            )
            return {
                "flat_data": flat_data,
                "record": record_fields,
                "case": case_data,
                "contact": contact_data,
                "respondent": resp_data,
                "original_fields": original_fields,
                "table_config": config,
            }
        else:
            # Clean record fields for State A script (remove attachments, link arrays)
            clean_record = self._clean_fields(record_fields)
            return {
                "record": clean_record,
                "case": case_data,
                "contact": contact_data,
                "respondent": resp_data,
                "original_fields": original_fields,
                "table_config": config,
            }

    # ============================================================
    # State A CROSSOVER CASCADE
    # ============================================================

    def _apply_state_a_crossover(self, table_key, record_fields, case_id):
        """
        For State A attorney forms (dissolution, income_wh, doc_exchange):
        Fetch client form records linked to the same Case and merge crossover fields.
        Only fills EMPTY fields in the attorney record.
        """
        if not case_id:
            return

        client_data = {}
        for client_key, client_config in STATE_A_CLIENT_TABLES.items():
            formula = f'FIND("{case_id}", ARRAYJOIN({{{client_config["case_link_field"]}}}))' 
            result = self.search_records(client_config["table_id"], formula)
            if result:
                client_data[client_key] = result
                logger.info(f"Found {client_key} data for crossover")

        if not client_data:
            logger.info("No client form data found for crossover")
            return

        # Apply State A crossover mappings
        self._apply_state_a_crossover_mappings(table_key, record_fields, client_data)

    def _apply_state_a_crossover_mappings(self, table_key, record, client_data):
        """Apply State A crossover field mappings from client forms to attorney forms."""
        di = client_data.get("dissolution_intake", {})
        pp = client_data.get("parenting_plan", {})
        ie = client_data.get("income_expenses", {})
        ps = client_data.get("property_statement", {})

        client_role = di.get("Client Role", "Petitioner")

        def set_if_empty(field, value):
            if not record.get(field) and value:
                record[field] = value

        if table_key in ("dissolution",):
            # From dissolution_intake
            set_if_empty("Marriage Date", self._format_date(di.get("Date of Marriage")))
            set_if_empty("Marriage Location", di.get("Place of Marriage"))
            set_if_empty("Separation Date", self._format_date(di.get("Date of Separation")))
            set_if_empty("Children Names and Ages", di.get("Children Details"))
            if di.get("Children Involved?"):
                set_if_empty("Has Unemancipated Children", True)
            else:
                set_if_empty("No Unemancipated Children", True)
            set_if_empty("Maiden Former Name", di.get("Wife's Maiden Name"))
            set_if_empty("New Full Name", di.get("Name to Restore"))
            set_if_empty("Name Change Restored", di.get("Name Restoration Requested"))

            # Role-dependent fields
            if client_role == "Petitioner":
                set_if_empty("Petitioner First", self._first_name(di.get("Client Name", "")))
                set_if_empty("Petitioner Last", self._last_name(di.get("Client Name", "")))
                set_if_empty("Respondent First", self._first_name(di.get("Opposing Party Name", "")))
                set_if_empty("Respondent Last", self._last_name(di.get("Opposing Party Name", "")))
                set_if_empty("Petitioner SSN Last 4", di.get("Client SSN (Last 4)"))
                set_if_empty("Respondent SSN Last 4", di.get("Opposing Party SSN (Last 4)"))
                set_if_empty("Certificate - Petitioner DOB", di.get("Client DOB"))
                set_if_empty("Certificate - Respondent DOB", di.get("Opposing Party DOB"))
                set_if_empty("Certificate - Petitioner Birthplace", di.get("Client Place of Birth"))
                set_if_empty("Certificate - Respondent Birthplace", di.get("Opposing Party Place of Birth"))
                set_if_empty("Certificate - Petitioner Address", di.get("Client Address"))
                set_if_empty("Certificate - Respondent Address", di.get("Opposing Party Address"))
            else:
                set_if_empty("Petitioner First", self._first_name(di.get("Opposing Party Name", "")))
                set_if_empty("Petitioner Last", self._last_name(di.get("Opposing Party Name", "")))
                set_if_empty("Respondent First", self._first_name(di.get("Client Name", "")))
                set_if_empty("Respondent Last", self._last_name(di.get("Client Name", "")))
                set_if_empty("Petitioner SSN Last 4", di.get("Opposing Party SSN (Last 4)"))
                set_if_empty("Respondent SSN Last 4", di.get("Client SSN (Last 4)"))
                set_if_empty("Certificate - Petitioner DOB", di.get("Opposing Party DOB"))
                set_if_empty("Certificate - Respondent DOB", di.get("Client DOB"))
                set_if_empty("Certificate - Petitioner Birthplace", di.get("Opposing Party Place of Birth"))
                set_if_empty("Certificate - Respondent Birthplace", di.get("Client Place of Birth"))
                set_if_empty("Certificate - Petitioner Address", di.get("Opposing Party Address"))
                set_if_empty("Certificate - Respondent Address", di.get("Client Address"))

            # From parenting_plan
            set_if_empty("Number of Children", str(pp.get("Number of Children", "")))
            set_if_empty("Certificate - Number of Children Under 18", pp.get("Number of Children"))
            set_if_empty("Part A Exhibit Number", pp.get("Exhibit Number"))

            # From income_expenses
            set_if_empty("Maint to Pet Amount", ie.get("Maintenance Alimony"))

        elif table_key == "income_wh":
            # From dissolution_intake
            if client_role == "Petitioner":
                set_if_empty("Obligor Name", di.get("Opposing Party Name"))
                set_if_empty("Obligor DOB", di.get("Opposing Party DOB"))
                set_if_empty("Obligor SSN", f"XXX-XX-{di.get('Opposing Party SSN (Last 4)', '')}")
                set_if_empty("Obligee Name", di.get("Client Name"))
                set_if_empty("Obligee DOB", di.get("Client DOB"))
                set_if_empty("Obligee SSN", f"XXX-XX-{di.get('Client SSN (Last 4)', '')}")
            else:
                set_if_empty("Obligor Name", di.get("Client Name"))
                set_if_empty("Obligor DOB", di.get("Client DOB"))
                set_if_empty("Obligor SSN", f"XXX-XX-{di.get('Client SSN (Last 4)', '')}")
                set_if_empty("Obligee Name", di.get("Opposing Party Name"))
                set_if_empty("Obligee DOB", di.get("Opposing Party DOB"))
                set_if_empty("Obligee SSN", f"XXX-XX-{di.get('Opposing Party SSN (Last 4)', '')}")

            # From parenting_plan
            num_children = pp.get("Number of Children", 0)
            support_field = f"Support Amount - {num_children} Children"
            set_if_empty("Current Support Amount", pp.get(support_field))
            for i in range(1, 5):
                set_if_empty(f"Child {i} Name", pp.get(f"Child {i} Name"))

            # From income_expenses
            set_if_empty("Spousal Support Current", ie.get("Maintenance Alimony"))

    # ============================================================
    # State B CROSSOVER CASCADE
    # ============================================================

    def _apply_state_b_crossover(self, table_key, record_fields, case_data, case_id):
        """
        For State B court forms: fetch intake data and apply crossover mappings.
        Uses state_b_crossover_map.json for field mappings.
        """
        intake_config = STATE_B_INTAKE_MAP.get(table_key)
        if not intake_config:
            return  # No intake mapping (e.g., cert_service)

        # Try to find intake record
        intake_fields = None

        # Method 1: Check Case record for direct link
        case_link_field = intake_config.get("case_link_on_case", "")
        if case_link_field and case_data:
            intake_id = self.get_first_linked_id(case_data, case_link_field)
            if intake_id:
                logger.info(f"Fetching State B intake via case link: {intake_id}")
                intake_fields = self.fetch_record(intake_config["intake_table_id"], intake_id)

        # Method 2: Search by case ID
        if not intake_fields and case_id:
            formula = f'FIND("{case_id}", ARRAYJOIN({{Case}}))'
            intake_fields = self.search_records(intake_config["intake_table_id"], formula)
            if intake_fields:
                logger.info("Found State B intake via search")

        if not intake_fields:
            logger.info(f"No intake data found for {table_key}")
            return

        # Load crossover mappings
        crossover_map = self._load_state_b_crossover_map()
        state_b_form_key = table_key.replace("state_b_", "")
        form_mappings = crossover_map.get(state_b_form_key, {}).get("fields", {})

        # Apply mappings
        for target_field, mapping in form_mappings.items():
            if record_fields.get(target_field):
                continue  # Don't overwrite existing data

            source_field = mapping.get("field") or mapping.get("fields")
            transform = mapping.get("transform", "")

            if isinstance(source_field, list):
                # Multiple source fields (e.g., combine assets)
                values = [str(intake_fields.get(f, "")) for f in source_field if intake_fields.get(f)]
                value = "\n".join(values) if values else ""
            else:
                value = intake_fields.get(source_field, "")

            if not value:
                continue

            # Apply transforms
            if transform == "age_from_dob":
                value = self._age_from_dob(value)
            elif transform == "state_is_state_b":
                value = str(value).upper() in ("STATE B", "STATE_B")
            elif transform == "date_to_text":
                value = self._format_date(value)
            elif transform == "extract_county":
                value = self._extract_place_part(value, "county")
            elif transform == "extract_state":
                value = self._extract_place_part(value, "state")
            elif transform == "extract_day":
                value = self._extract_date_part(value, "day")
            elif transform == "extract_year":
                value = self._extract_date_part(value, "year")
            elif transform == "to_currency":
                try:
                    value = f"${float(value):,.2f}"
                except (ValueError, TypeError):
                    pass

            if value is not None and value != "":
                record_fields[target_field] = value

    def _load_state_b_crossover_map(self):
        """Load State B crossover mappings from JSON file."""
        map_path = os.path.join(os.path.dirname(__file__), "state_b_crossover_map.json")
        try:
            with open(map_path) as f:
                data = json.load(f)
            # Remove description key
            return {k: v for k, v in data.items() if not k.startswith("_")}
        except Exception as e:
            logger.error(f"Failed to load State B crossover map: {e}")
            return {}

    # ============================================================
    # BUILD State B FLAT DATA
    # ============================================================

    def _build_state_b_flat_data(self, table_key, record_fields, case_data, contact_data, resp_data, extra_contacts):
        """Build flat data dict for State B auto-fill script."""
        flat = {}

        # All record fields
        flat.update(record_fields)

        # Case data
        flat["case_number"] = case_data.get("Court Case Number", "")
        flat["county"] = case_data.get("County", record_fields.get("County", ""))

        # Contact data based on form type
        if contact_data:
            c = contact_data
            if table_key in ("state_b_joint_dissolution", "state_b_invalidity", "state_b_nonparent_visitation"):
                flat["petitioner_name"] = c.get("Contact Name", "")
                flat["petitioner_first_name"] = c.get("First Name", "")
                flat["petitioner_last_name"] = c.get("Last Name", "")
                flat["petitioner_email"] = c.get("Email", "")
                flat["petitioner_phone"] = c.get("Phone Number", "")
            elif table_key == "state_b_child_support":
                flat["obligor_name"] = c.get("Contact Name", "")
                flat["obligor_first_name"] = c.get("First Name", "")
                flat["obligor_last_name"] = c.get("Last Name", "")
            elif table_key == "state_b_cert_dissolution":
                flat["party_a_name"] = c.get("Contact Name", "")
                flat["party_a_first_name"] = c.get("First Name", "")
                flat["party_a_last_name"] = c.get("Last Name", "")
                flat["party_a_dob"] = c.get("Date of Birth", "")
                flat["party_a_birthplace"] = c.get("Place of Birth", "")
            elif table_key == "state_b_cert_adoption":
                flat["adoptee_name"] = c.get("Contact Name", "")
                flat["adoptee_first_name"] = c.get("First Name", "")
                flat["adoptee_last_name"] = c.get("Last Name", "")
                flat["adoptee_dob"] = c.get("Date of Birth", "")
            elif table_key == "state_b_cert_service":
                flat["sender_name"] = c.get("Contact Name", "")
                flat["sender_address"] = c.get("Street Address", "")
                flat["sender_city"] = c.get("City", "")
                flat["sender_state"] = c.get("State", "")
                flat["sender_zip"] = c.get("Zip Code", "")

        if resp_data:
            r = resp_data
            if table_key in ("state_b_joint_dissolution", "state_b_invalidity", "state_b_nonparent_visitation"):
                flat["respondent_name"] = r.get("Contact Name", "")
                flat["respondent_first_name"] = r.get("First Name", "")
                flat["respondent_last_name"] = r.get("Last Name", "")
                flat["respondent_email"] = r.get("Email", "")
                flat["respondent_phone"] = r.get("Phone Number", "")
            elif table_key == "state_b_child_support":
                flat["obligee_name"] = r.get("Contact Name", "")
                flat["obligee_first_name"] = r.get("First Name", "")
                flat["obligee_last_name"] = r.get("Last Name", "")
            elif table_key == "state_b_cert_dissolution":
                flat["party_b_name"] = r.get("Contact Name", "")
                flat["party_b_first_name"] = r.get("First Name", "")
                flat["party_b_last_name"] = r.get("Last Name", "")
                flat["party_b_dob"] = r.get("Date of Birth", "")
                flat["party_b_birthplace"] = r.get("Place of Birth", "")

        # Extra contacts (children for child support, parent 2 for adoption)
        for key, c in extra_contacts.items():
            if key.startswith("child_"):
                n = key.split("_")[1]
                flat[f"child_{n}_name"] = c.get("Contact Name", "")
                flat[f"child_{n}_dob"] = c.get("Date of Birth", "")
                flat[f"child_{n}_ssn"] = c.get("SSN Last 4", "")
            elif key == "parent_2":
                flat["parent2_name"] = c.get("Contact Name", "")
                flat["parent2_first_name"] = c.get("First Name", "")
                flat["parent2_last_name"] = c.get("Last Name", "")

        return flat

    # ============================================================
    # UPDATE AIRTABLE WITH PDFS
    # ============================================================

    def update_record_with_pdfs(self, table_key, record_id, attachment_urls):
        """
        Update the Airtable record with generated PDF attachments and status.
        Uses PATCH to only update specific fields (safe, no data loss).
        """
        config = FORM_TABLES.get(table_key)
        if not config:
            return

        table_id = config["table_id"]
        attachment_fields = config.get("attachment_fields", [])

        fields = {"Status": "PDF Generated"}

        # Distribute attachments across attachment fields
        if len(attachment_fields) == 1:
            # Single attachment field — put all PDFs in it
            fields[attachment_fields[0]] = [
                {"url": a["url"], "filename": a["filename"]} for a in attachment_urls
            ]
        else:
            # Multiple attachment fields — distribute by index
            for i, att_field in enumerate(attachment_fields):
                if i < len(attachment_urls):
                    fields[att_field] = [
                        {"url": attachment_urls[i]["url"], "filename": attachment_urls[i]["filename"]}
                    ]

        url = f"{self.base_url}/{table_id}/{record_id}"
        self._patch(url, {"fields": fields})
        logger.info(f"Record {record_id} updated: status=PDF Generated, {len(attachment_urls)} attachments")

    # ============================================================
    # HELPERS
    # ============================================================

    def _set_party_names(self, table_key, case_data, contact_data, resp_data):
        """Set Petitioner/Respondent names in case_data for State A script."""
        if table_key in ("property", "doc_exchange", "income_expenses"):
            case_data["Petitioner Name"] = contact_data.get("Contact Name", case_data.get("Client Name", ""))
        elif table_key == "parenting":
            case_data["Petitioner Name"] = contact_data.get("Contact Name", "")
            case_data["Respondent Name"] = resp_data.get("Contact Name", "")
        elif table_key in ("dissolution", "income_wh"):
            case_data["Petitioner Name"] = contact_data.get("Contact Name", "")
            case_data["Respondent Name"] = resp_data.get("Contact Name", "")

    def _clean_fields(self, fields):
        """Remove non-writable fields (attachments, link arrays) for the State A script."""
        clean = {}
        for key, val in fields.items():
            # Skip attachment objects
            if isinstance(val, list) and len(val) > 0 and isinstance(val[0], dict) and "url" in val[0]:
                continue
            # Skip link arrays (arrays of record IDs)
            if isinstance(val, list) and len(val) > 0 and isinstance(val[0], str) and val[0].startswith("rec"):
                continue
            # Skip error/formula objects
            if isinstance(val, dict) and ("specialValue" in val or "error" in val):
                continue
            clean[key] = val
        return clean

    def _format_date(self, date_str):
        """Convert date string to MM/DD/YYYY."""
        if not date_str:
            return ""
        try:
            if "T" in str(date_str):
                date_str = str(date_str).split("T")[0]
            dt = datetime.strptime(str(date_str), "%Y-%m-%d")
            return dt.strftime("%m/%d/%Y")
        except Exception:
            return str(date_str)

    def _age_from_dob(self, dob_str):
        """Calculate age from DOB string."""
        if not dob_str:
            return ""
        try:
            if "T" in str(dob_str):
                dob_str = str(dob_str).split("T")[0]
            dob = datetime.strptime(str(dob_str), "%Y-%m-%d").date()
            today = date.today()
            age = today.year - dob.year - ((today.month, today.day) < (dob.month, dob.day))
            return str(age)
        except Exception:
            return str(dob_str)

    def _extract_place_part(self, place_str, part):
        """Extract county or state from a place string like 'City, County, State'."""
        if not place_str:
            return ""
        parts = [p.strip() for p in str(place_str).split(",")]
        if part == "county":
            return parts[1] if len(parts) > 1 else ""
        elif part == "state":
            return parts[-1] if len(parts) > 1 else ""
        return ""

    def _extract_date_part(self, date_str, part):
        """Extract day or year from a date string."""
        if not date_str:
            return ""
        try:
            if "T" in str(date_str):
                date_str = str(date_str).split("T")[0]
            dt = datetime.strptime(str(date_str), "%Y-%m-%d")
            if part == "day":
                return str(dt.day)
            elif part == "year":
                return str(dt.year)
            elif part == "month":
                return str(dt.month)
        except Exception:
            pass
        return str(date_str)

    def _first_name(self, full_name):
        """Extract first name from full name."""
        parts = str(full_name).strip().split()
        return parts[0] if parts else ""

    def _last_name(self, full_name):
        """Extract last name from full name."""
        parts = str(full_name).strip().split()
        return parts[-1] if len(parts) > 1 else ""
