#!/usr/bin/env python3
"""
State B Family Law Court Forms Auto-Fill Script
Handles all 7 fillable State B forms using PyMuPDF
"""

import fitz  # PyMuPDF
import json
import sys
import os
from datetime import datetime

# ============================================================
# CONFIGURATION
# ============================================================

BASE_ID = "app_REDACTED_01"

FORMS = {
    "joint_dissolution": {
        "pdf": "Joint Simplified Dissolution of Marriage.pdf",
        "table_id": "tbl_REDACTED_09",
        "table_name": "State B Joint Simplified Dissolution",
        "output_suffix": "state_b_joint_dissolution",
        "client_filled": True,
    },
    "child_support": {
        "pdf": "Child Support Data Sheet.pdf",
        "table_id": "tbl_REDACTED_10",
        "table_name": "State B Child Support Data Sheet",
        "output_suffix": "state_b_child_support",
        "client_filled": True,
    },
    "cert_dissolution": {
        "pdf": "Certificate of Dissolution of Marriage.pdf",
        "table_id": "tbl_REDACTED_11",
        "table_name": "State B Certificate of Dissolution",
        "output_suffix": "state_b_cert_dissolution",
        "client_filled": False,
    },
    "cert_adoption": {
        "pdf": "Certificate of Adoption.pdf",
        "table_id": "tbl_REDACTED_12",
        "table_name": "State B Certificate of Adoption",
        "output_suffix": "state_b_cert_adoption",
        "client_filled": False,
    },
    "cert_service": {
        "pdf": "Family Certificate of Service.pdf",
        "table_id": "tbl_REDACTED_13",
        "table_name": "State B Family Certificate of Service",
        "output_suffix": "state_b_cert_service",
        "client_filled": False,
    },
    "invalidity": {
        "pdf": "Petition for Declaration of Invalidity of Marriage.pdf",
        "table_id": "tbl_REDACTED_14",
        "table_name": "State B Petition for Invalidity",
        "output_suffix": "state_b_invalidity",
        "client_filled": True,
    },
    "nonparent_visitation": {
        "pdf": "Petition for Non-Parent Visitation.pdf",
        "table_id": "tbl_REDACTED_15",
        "table_name": "State B Petition for Non-Parent Visitation",
        "output_suffix": "state_b_nonparent_visitation",
        "client_filled": True,
    },
}

PDF_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "templates", "state_b")
OUTPUT_DIR = os.environ.get("OUTPUT_DIR", "/tmp/generated")

# ============================================================
# FIELD MAPPINGS
# ============================================================

def get_field_mappings(form_type, data):
    """Return dict of {pdf_field_name: value} for the given form type."""
    
    # Helper to safely get nested data
    def g(key, default=""):
        val = data.get(key, default)
        if val is None:
            return default
        return str(val) if not isinstance(val, bool) else val

    def gb(key):
        """Get boolean/checkbox value"""
        val = data.get(key, False)
        return bool(val)
    
    # Contact data shortcuts (resolved from linked records)
    pet_first = g("petitioner_first_name", "")
    pet_last = g("petitioner_last_name", "")
    pet_name = f"{pet_first} {pet_last}".strip() or g("petitioner_name", "")
    resp_first = g("respondent_first_name", "")
    resp_last = g("respondent_last_name", "")
    resp_name = f"{resp_first} {resp_last}".strip() or g("respondent_name", "")
    
    case_number = g("case_number", "")
    county = g("county", "")
    
    if form_type == "joint_dissolution":
        m = {}
        # Page 5 - Petition header
        m["PETITIONER"] = pet_name
        m["Case No"] = case_number
        m["RESPONDENT"] = resp_name
        m["Now comes Petitioners"] = pet_name
        m["without counsel and Respondent"] = resp_name
        
        # Petitioner info
        m["The Petitioners is presently"] = g("Petitioner Age")
        m["years of age Petitioners occupation is"] = g("Petitioner Occupation")
        m["Petitioners resides at the address of"] = g("Petitioner Address")
        m["undefined"] = g("Petitioner City")
        m["State of"] = g("Petitioner State")
        if gb("Petitioner State B Resident"):
            m["Check Box6"] = True  # State B resident
        else:
            m["Check Box7"] = True  # Not State B resident
        
        # Respondent info
        m["The Respondent is presently"] = g("Respondent Age")
        m["years of age Respondents occupation is"] = g("Respondent Occupation")
        m["resides at the address of"] = g("Respondent Address")
        m["undefined_2"] = g("Respondent City")
        m["State of_2"] = g("Respondent State")
        if gb("Respondent State B Resident"):
            m["Check Box8"] = True
        else:
            m["Check Box9"] = True
        
        # Marriage info
        marriage_date = g("Marriage Date")
        if marriage_date:
            parts = marriage_date.split("/") if "/" in marriage_date else marriage_date.split("-")
            if len(parts) >= 3:
                m["petition they were married on 1"] = parts[1] if "/" in marriage_date else parts[2]  # day
                m["petition they were married on 2"] = parts[0] if "/" in marriage_date else parts[1]  # month
        m["County State of"] = g("Marriage County")
        m["by the parties and"] = g("Marriage State")
        
        # Separation info
        m["parties have lived separate and apart since the"] = g("Separation Day")
        m["day of_2"] = ""  # month
        m["20"] = g("Separation Year")
        
        # Page 6 - Financial
        m["sources is"] = g("Petitioner Gross Annual Income")
        m["the Respondents gross annual income from all sources is"] = g("Respondent Gross Annual Income")
        
        # Name restoration
        m["s formermaiden name was"] = g("Wife Former Maiden Name")
        m["OPTIONAL That"] = g("Wife Current Name")
        
        # Addresses
        m["Address 1"] = g("Petitioner Address")
        m["Address 2"] = f"{g('Petitioner City')}, {g('Petitioner State')}"
        m["Phone Number"] = g("petitioner_phone", "")
        m["Email Address"] = g("petitioner_email", "")
        m["Address 1_2"] = g("Respondent Address")
        m["Address 2_2"] = f"{g('Respondent City')}, {g('Respondent State')}"
        m["Phone Number_2"] = g("respondent_phone", "")
        m["Email Address_2"] = g("respondent_email", "")
        
        # Page 7 - Verification
        m["Type or Print Petitioners Name"] = pet_name
        m["Type or Print Respondents Name"] = resp_name
        
        # Page 8 - Property division header
        m["PETITIONER_2"] = pet_name
        m["Case No_2"] = case_number
        m["RESPONDENT_2"] = resp_name
        m["Type or Print Petitioners Name_2"] = pet_name
        m["Type or Print Respondents Name_2"] = resp_name
        
        # Parse marital assets (pipe-separated: "Description | Value | Recipient")
        assets_text = g("Marital Assets")
        if assets_text:
            lines = [l.strip() for l in assets_text.split("\n") if l.strip()]
            for idx, line in enumerate(lines[:15]):
                parts = [p.strip() for p in line.split("|")]
                desc = parts[0] if len(parts) > 0 else ""
                recipient = parts[-1] if len(parts) > 1 else ""
                m[f"Enter name of Party Husband or Wife who will receive the asset1.{idx}.0"] = desc
                m[f"Enter name of Party Husband or Wife who will receive the asset1.{idx}.1"] = recipient
        
        # Page 9 - Debts
        debts_text = g("Marital Debts")
        if debts_text:
            lines = [l.strip() for l in debts_text.split("\n") if l.strip()]
            for idx, line in enumerate(lines[:15]):
                parts = [p.strip() for p in line.split("|")]
                amount = parts[0] if len(parts) > 0 else ""
                desc = parts[1] if len(parts) > 1 else parts[0]
                acct = parts[2] if len(parts) > 2 else ""
                responsible = parts[-1] if len(parts) > 1 else ""
                if idx == 0:
                    m["Amount"] = amount
                    m["Text10.0"] = desc
                    m["List Account Number Where applicable"] = acct
                    m["Enter name of Party husband or wife who will be responsible for paying the Debt or Liability"] = responsible
                else:
                    suffix = f"_{idx+1}" if idx > 0 else ""
                    m[f"{idx+1}"] = amount
                    m[f"Text10.{idx}"] = desc
                    m[f"List Account Number Where applicable{suffix}"] = acct
                    m[f"Enter name of Party husband or wife who will be responsible for paying the Debt or Liability{suffix}"] = responsible
        
        # Page 9 signatures
        m["Address 1_3"] = g("Petitioner Address")
        m["Address 2_3"] = f"{g('Petitioner City')}, {g('Petitioner State')}"
        m["Phone Number_3"] = g("petitioner_phone", "")
        m["Email Address_3"] = g("petitioner_email", "")
        m["Address"] = g("Respondent Address")
        m["undefined_8"] = f"{g('Respondent City')}, {g('Respondent State')}"
        m["Phone Number_4"] = g("respondent_phone", "")
        m["Email Address_4"] = g("respondent_email", "")
        
        # Page 10 - Judgment
        m["Type or Print Petitioners Name_3"] = pet_name
        m["Petitioner"] = pet_name
        m["Case No_3"] = case_number
        m["Type or Print Respondents Name_3"] = resp_name
        m["Respondent"] = resp_name
        m["Type or Print Petitioners Name andor Respondents name or Both Names"] = pet_name
        m["andor"] = resp_name
        m["married on the"] = g("Judgment Marriage Day")
        m["day of_5"] = g("Judgment Marriage Month")
        m["20_6"] = g("Judgment Marriage Year")
        m["and the marriage was registered in"] = g("Judgment Marriage County")
        m["undefined_9"] = g("Judgment Marriage State")
        
        # Page 11 - Name restoration in judgment
        m["Wifes Current Name"] = g("Wife Current Name")
        m["Wifes Maiden OR Former Name"] = g("Wife Former Maiden Name")
        m["Wifes Current Name_2"] = g("Wife Current Name")
        m["Wifes Former or Maiden Name"] = g("Wife Former Maiden Name")
        
        return m
    
    elif form_type == "child_support":
        m = {}
        m["Petitioner Plaintiff"] = pet_name
        m["Respondent Defendant"] = resp_name
        m["Case No"] = case_number
        m["County"] = county
        m["Date"] = g("Date", datetime.now().strftime("%m/%d/%Y"))
        
        # Obligor info (left column)
        obligor_name = g("obligor_name", pet_name)
        obligor_parts = obligor_name.split() if obligor_name else []
        m["Text2"] = obligor_parts[-1] if obligor_parts else ""  # Last name
        m["Text3"] = obligor_parts[0] if obligor_parts else ""  # First name
        m["Text4"] = obligor_parts[1][0] if len(obligor_parts) > 2 else ""  # Middle initial
        
        # Obligor address
        obligor_addr = g("Obligor Residential Address")
        m["Text9"] = obligor_addr
        
        obligor_email = g("Obligor Email", g("obligor_email", ""))
        m["Text12"] = obligor_email
        
        obligor_mail = g("Obligor Mailing Address")
        m["Text17"] = obligor_mail
        
        m["Date of Birth"] = g("obligor_dob", "")
        m["Drivers License No"] = g("obligor_dl", "")
        m[" Social Security No"] = g("obligor_ssn", "")
        m["Home Phone No"] = g("Obligor Home Phone", g("obligor_phone", ""))
        m["Employers Name Company"] = g("Obligor Employer Name")
        
        # Obligor employer address (multiline -> split)
        emp_addr = g("Obligor Employer Address")
        emp_lines = [l.strip() for l in emp_addr.split("\n") if l.strip()] if emp_addr else []
        m["Text23"] = emp_lines[0] if len(emp_lines) > 0 else ""
        m["Text24"] = emp_lines[1] if len(emp_lines) > 1 else ""
        m["Text25"] = emp_lines[2] if len(emp_lines) > 2 else ""
        
        m["Employers ID No"] = g("Obligor Employer ID")
        m["Work Phone No"] = g("Obligor Work Phone")
        
        if gb("Obligor Military Service"):
            m["YES1"] = True
        else:
            m["NO1"] = True
        
        # Obligee info (right column)
        obligee_name = g("obligee_name", resp_name)
        obligee_parts = obligee_name.split() if obligee_name else []
        m["Text5"] = obligee_parts[-1] if obligee_parts else ""
        m["Text6"] = obligee_parts[0] if obligee_parts else ""
        m["Text8"] = obligee_parts[1][0] if len(obligee_parts) > 2 else ""
        
        obligee_addr = g("Obligee Residential Address")
        m["Text13"] = obligee_addr
        
        obligee_email = g("Obligee Email", g("obligee_email", ""))
        m["Text16"] = obligee_email
        
        obligee_mail = g("Obligee Mailing Address")
        m["Text20"] = obligee_mail
        
        m["Date of Birth_2"] = g("obligee_dob", "")
        m["Drivers License No_2"] = g("obligee_dl", "")
        m["Social Security No"] = g("obligee_ssn", "")
        m["Home Phone No_2"] = g("Obligee Home Phone", g("obligee_phone", ""))
        m["Employers Name Company_2"] = g("Obligee Employer Name")
        
        emp_addr2 = g("Obligee Employer Address")
        emp_lines2 = [l.strip() for l in emp_addr2.split("\n") if l.strip()] if emp_addr2 else []
        m["Text26"] = emp_lines2[0] if len(emp_lines2) > 0 else ""
        m["Text27"] = emp_lines2[1] if len(emp_lines2) > 1 else ""
        m["Text28"] = emp_lines2[2] if len(emp_lines2) > 2 else ""
        
        m["Employers ID No_2"] = g("Obligee Employer ID")
        m["Work Phone No_2"] = g("Obligee Work Phone")
        
        if gb("Obligee Military Service"):
            m["YES2"] = True
        else:
            m["NO2"] = True
        
        # Children (up to 5, from linked contacts)
        for i in range(1, 6):
            child_key = f"child_{i}"
            child_name = g(f"{child_key}_name", "")
            child_parts = child_name.split() if child_name else []
            m[f"LAST{i}"] = child_parts[-1] if child_parts else ""
            m[f"FIRST{i}"] = child_parts[0] if child_parts else ""
            m[f"MIDDLE INITIAL{i}"] = child_parts[1][0] if len(child_parts) > 2 else ""
            m[f"DATE OF BIRTH{i}"] = g(f"{child_key}_dob", "")
            m[f"SOCIAL SECURITY NUMBER{i}"] = g(f"{child_key}_ssn", "")
        
        return m
    
    elif form_type == "cert_dissolution":
        m = {}
        
        # This form repeats on 4 pages. Fill all 4 copies.
        # Page 1 includes extra statistical fields (50-71)
        dissolution_type = g("Dissolution Type", "Dissolution")
        party_a_role = g("Party A Role", "Husband")
        party_b_role = g("Party B Role", "Wife")
        petitioner_who = g("Petitioner", "A")
        decree_type = g("Decree Type", "Dissolution")
        
        # Party A data (from linked contact)
        a_first = g("party_a_first_name", "")
        a_last = g("party_a_last_name", "")
        a_name = f"{a_first} {a_last}".strip() or g("party_a_name", "")
        
        # Party B data
        b_first = g("party_b_first_name", "")
        b_last = g("party_b_last_name", "")
        b_name = f"{b_first} {b_last}".strip() or g("party_b_name", "")
        
        # Fill each page (4 copies)
        for page in range(4):
            suffix = f"" if page == 0 else ""  # All pages use same field names (indexed by page)
            # Note: PyMuPDF handles page-specific fields via widget.rect location
            # Fields repeat with same names on different pages
            pass
        
        # For the Certificate of Dissolution, fields repeat on pages 1-4
        # PyMuPDF will find all widgets with the same name across pages
        # We set the value once and it fills ALL copies
        m["DissolutionType"] = dissolution_type
        m["County"] = county
        m["CourtFileNumber"] = case_number
        m["StateFileNumber"] = g("State File Number")
        
        # Party A role radio button
        role_map_a = {"Husband": 0, "Wife": 1, "Spouse": 2, "Partner": 3}
        # Radio buttons for A - set the appropriate one
        # The "A" radio button has 4 options on each page
        
        m["Name_First_A"] = a_name
        m["LastName_BirthCertificate_A"] = g("party_a_birth_last_name", a_last)
        m["Sex_A"] = g("party_a_sex", "M" if party_a_role in ["Husband"] else "F")
        m["SSN_A"] = g("party_a_ssn", "")
        m["Residence_A"] = g("party_a_residence", g("party_a_address", ""))
        m["County_A"] = g("party_a_county", "")
        m["State_A"] = g("party_a_state", "State B")
        m["Birthplace_A"] = g("party_a_birthplace", "")
        m["DOB_A"] = g("party_a_dob", "")
        m["AgeNow_A"] = g("party_a_age", "")
        
        m["Name_First_B"] = b_name
        m["LastName_BirthCertificate_B"] = g("party_b_birth_last_name", b_last)
        m["Sex_B"] = g("party_b_sex", "F" if party_b_role in ["Wife"] else "M")
        m["SSN_B"] = g("party_b_ssn", "")
        m["Residence_B"] = g("party_b_residence", g("party_b_address", ""))
        m["County_B"] = g("party_b_county", "")
        m["State_B"] = g("party_b_state", "State B")
        m["Birthplace_B"] = g("party_b_birthplace", "")
        m["DOB_B"] = g("party_b_dob", "")
        m["AgeNow_B"] = g("party_b_age", "")
        
        m["DateThisMarriage"] = g("marriage_date", "")
        m["PlaceThisMarriage"] = g("marriage_place", "")
        m["CountyThisMarriage"] = g("marriage_county", "")
        m["StateThisMarriage(Not US, Country)"] = g("marriage_state", "")
        m["DateCoupleLastResidedSameHoushold"] = g("last_resided_together", "")
        m["NumberChildrenThisMarriage"] = g("Number Children This Marriage", "0")
        m["ChildrenUnder18ThisHousehold"] = g("Children Under 18 Household", "0")
        
        m["Petitioner"] = petitioner_who
        m["DecreeType"] = decree_type
        m["LegalGrounds"] = g("Legal Grounds", "Irreconcilable differences")
        
        # Custody fields
        custody = g("Custody Awarded To", "")
        m["16A"] = custody if petitioner_who == "A" and custody else ""
        m["16B"] = custody if petitioner_who == "B" and custody else ""
        m["16Joint"] = "Joint" if "joint" in custody.lower() else ""
        
        m["LegalRepresentative_NameAddress"] = g("Legal Representative", "")
        m["Date_RecordingDecree"] = g("Date Recording Decree", "")
        
        # Page 1 only - Statistical data
        m["RaceA"] = g("Party A Race")
        m["Education_Elementary_SecondaryA"] = g("Party A Education Elem Secondary")
        m["Education_CollegeA"] = g("Party A Education College")
        m["NumberThisMarriageA"] = g("Party A Number This Marriage", "")
        m["LastMarriage_TypeA"] = g("Party A Last Marriage Type")
        m["LastMarriage_HowA"] = g("Party A Last Marriage How Ended")
        m["LastMarriage_WhenA"] = g("Party A Last Marriage When")
        m["LastMarriage_WhereA"] = g("Party A Last Marriage Where")
        m["RaceB"] = g("Party B Race")
        m["Education_CollegeB"] = g("Party B Education College")
        m["NumberThisMarriageB"] = g("Party B Number This Marriage", "")
        m["LastMarriage_TypeB"] = g("Party B Last Marriage Type")
        m["LastMarriage_HowB"] = g("Party B Last Marriage How Ended")
        m["LastMarriage_WhenB"] = g("Party B Last Marriage When")
        m["LastMarriage_WhereB"] = g("Party B Last Marriage Where")
        
        # Hispanic origin
        ha = g("Party A Hispanic Origin", "")
        hb = g("Party B Hispanic Origin", "")
        if ha.lower() == "yes":
            m["HispanicOriginA"] = True  # First radio = Yes
        m["HispanicOrigin_SpecifyA"] = g("Party A Hispanic Specify")
        if hb.lower() == "yes":
            m["HispanicOriginB"] = True
        m["HispanicOrigin_SpecifyB"] = g("Party B Hispanic Specify")
        
        return m
    
    elif form_type == "cert_adoption":
        m = {}
        # Child info at birth
        m["Name"] = g("adoptee_name", "")
        m["Date_of_Birth"] = g("adoptee_dob", "")
        m["State_File_Number"] = g("State File Number")
        m["Place_of_Birth"] = g("adoptee_birthplace", "")
        m["Mother/Co-Parent\'s Name"] = g("adoptee_mother_name", "")
        m["Father/Co-Parent\'s Name"] = g("adoptee_father_name", "")
        
        # Sex radio
        sex = g("adoptee_sex", "").upper()
        # Radio buttons: first = Male, second = Female
        
        # Child's new name
        m["AA_FirstName(s)"] = g("Adoptee New First Name")
        m["AA_MiddleName(s)"] = g("Adoptee New Middle Name")
        m["AA_LastName(s)"] = g("Adoptee New Last Name")
        
        # Parent 1
        p1_type = g("Parent 1 Type", "")
        m["P1_Name"] = g("parent1_name", "")
        m["P1_DOB"] = g("parent1_dob", "")
        m["P!_POB"] = g("parent1_birthplace", "")  # Note: typo in PDF field name
        m["P1_LegalName"] = g("Parent 1 Legal Name")
        
        # Parent 2
        m["P2_Name"] = g("parent2_name", "")
        m["P2_DOB"] = g("parent2_dob", "")
        m["P2_POB"] = g("parent2_birthplace", "")
        m["P2_LegalName"] = g("Parent 2 Legal Name")
        
        # Address
        m["AP_Street"] = g("Adoptive Parents Street")
        m["AP_City"] = g("Adoptive Parents City")
        m["AP_State"] = g("Adoptive Parents State")
        m["AP_ZIP_Code"] = g("Adoptive Parents ZIP")
        m["AP_County"] = g("Adoptive Parents County")
        m["AP_CurrentMailingAddress_PhoneNumber"] = g("Adoptive Parents Phone")
        
        # Attorney
        m["Attorney_Name"] = g("Attorney Name")
        m["Attorney_MailingAddress_TelephoneNumber"] = g("Attorney Address Phone")
        
        # New birth certificate
        new_bc = g("New Birth Certificate", "")
        if new_bc.lower() == "yes":
            pass  # Set radio button
        
        bc_type = g("Birth Certificate Type", "")
        
        # Certification
        m["Certification_County"] = g("Certification County")
        m["Certification_CaseNumber"] = case_number
        m["Certification_DecreeDate"] = g("Certification Decree Date", "")
        
        return m
    
    elif form_type == "cert_service":
        m = {}
        m["PETITIONER"] = pet_name
        m["CASE NO"] = case_number
        m["RESPONDENT"] = resp_name
        
        service_date = g("Service Day")
        m["DAY OF"] = service_date
        m["20"] = g("Service Month Year")
        
        m["TO"] = g("Documents Served", "")
        m["NAME"] = g("Served To Name")
        m["ADDRESS"] = g("Served To Address")
        m["CITY STATE ZIP CODE"] = g("Served To City State ZIP")
        
        m["NAME_2"] = g("Sender Name", g("sender_name", pet_name))
        m["ADDRESS_2"] = g("Sender Address")
        m["CITY STATE ZIP CODE_2"] = g("Sender City State ZIP")
        m["PHONE"] = g("Sender Phone")
        m["EMAIL ADDRESS"] = g("Sender Email")
        
        return m
    
    elif form_type == "invalidity":
        m = {}
        m["JUDICIAL CIRCUIT"] = g("Judicial Circuit")
        m["COUNTY STATE_B"] = g("County")
        m["Petitioner"] = pet_name
        m["Respondent"] = resp_name
        
        m["your name ask the court to declare my marriage to the Respondent"] = pet_name
        m["spouses name invalid The following is true"] = resp_name
        m["county State B"] = g("Residence County")
        m["city"] = g("Marriage City")
        m["county State B on"] = g("Marriage County")
        m["date of marriage The marriage was registered with the Clerk of"] = g("Marriage Date", "")
        m["county in"] = g("Marriage Registration County")
        m["city_2"] = g("Cohabitation City")
        m["county State B and we lived together until about"] = g("Cohabitation County")
        m["date of separation"] = g("Separation Date")
        
        # Former name
        m["your full former name"] = g("petitioner_former_name", "")
        
        # Grounds checkboxes
        m["Check Box7"] = gb("Ground Inability to Consummate")
        m["Check Box8"] = gb("Ground Fraud")
        m["Check Box9"] = gb("Ground Underage")
        m["Check Box10"] = gb("Ground Prior Marriage")
        m["Check Box1"] = gb("Ground Lack of Consent")
        
        # Fraud section (page 2)
        m["date of consent in"] = g("Force Consent Date")
        m["city_3"] = g("Force Consent City")
        m["county"] = g("Force Consent County")
        m["state and at other times and places Respondent"] = g("Force Consent State")
        m["Text6"] = g("Fraud Details", "")
        m["date of separation when I found"] = g("Fraud Discovery Date")
        
        # Underage section (page 3)
        m["your name by my"] = pet_name
        m["write mother father or"] = g("Guardian Relationship")
        m["mother father or guardians name claim"] = g("Guardian Name")
        m["age when you got married years"] = g("Underage Age at Marriage", "")
        m["your birth date My parents or guardian did not"] = g("Underage Birth Date", "")
        
        # Prior marriage section
        m["name of legal spouse The Respondent and"] = g("Prior Spouse Name")
        m["city_4"] = g("Prior Marriage City")
        m["county state on"] = g("Prior Marriage County State")
        m["date of marriage"] = g("Prior Marriage Date")
        
        # Relief checkboxes (page 4)
        m["Check Box6"] = gb("Want Property Distribution")
        m["Check Box11"] = gb("Want Maintenance")
        m["Check Box12"] = gb("Want Name Restoration")
        
        m["Print name"] = pet_name
        m["Address"] = g("petitioner_address", "")
        m["Phone number"] = g("petitioner_phone", "")
        
        return m
    
    elif form_type == "nonparent_visitation":
        m = {}
        m["IN THE CIRCUIT COURT OF"] = g("Circuit Court Of")
        m["Petitioner your name"] = pet_name
        m["vs"] = resp_name
        m["PETITION FOR NONPARENT VISITATION"] = ""  # Title, not a data field
        
        # Children
        children_text = g("Children Names DOBs")
        if children_text:
            lines = [l.strip() for l in children_text.split("\n") if l.strip()]
            m["List names and dates of birth 1"] = lines[0] if len(lines) > 0 else ""
            m["List names and dates of birth 2"] = lines[1] if len(lines) > 1 else ""
            m["undefined"] = lines[2] if len(lines) > 2 else ""
        
        # Other household members
        other_text = g("Other Household Members")
        if other_text:
            lines = [l.strip() for l in other_text.split("\n") if l.strip()]
            m["List names and relationship to childchildren 1"] = lines[0] if len(lines) > 0 else ""
            m["List names and relationship to childchildren 2"] = lines[1] if len(lines) > 1 else ""
        
        # Prior case checkboxes
        m["Check Box1"] = gb("Prior Court Case Exists")
        m["Check Box2"] = False  # divorce
        m["Check Box3"] = False  # parentage
        m["Check Box4"] = False  # other
        
        # Prior case details
        if gb("Prior Court Case Exists"):
            m["visitation     guardianship case affecting the childchildren Here are the details of that case"] = g("Prior Case Type")
            m["The names of the parties"] = g("Prior Case Parties")
            m["c"] = g("Prior Case County")
            m["d 1"] = g("Prior Case Details 1")
            m["d 2"] = g("Prior Case Details 2")
        
        m["The childchildren currently livelives in"] = g("Children Residence County")
        
        # Parent status checkboxes
        m["Check Box5"] = gb("Parent Deceased")
        m["Check Box6"] = gb("Parent Missing 90 Days")
        m["Check Box7"] = gb("Parent Incompetent")
        m["Check Box8"] = gb("Parent Has Guardian")
        m["has been missing for at least 90 days"] = g("Missing Parent Name")
        
        m["Check Box9"] = gb("Unreasonable Denial")
        m["Check Box20"] = gb("Serious Physical Harm Risk")
        m["Check Box21"] = gb("Fit Parent Presumption Addressed")
        
        # Contact info
        m["CityStateZip"] = g("Petitioner City State ZIP")
        m["Telephone"] = g("Petitioner Phone")
        m["Email"] = g("Petitioner Email")
        
        return m
    
    return {}


# ============================================================
# PDF FILLING ENGINE
# ============================================================

def fill_pdf(pdf_path, output_path, field_values):
    """Fill a PDF form with the given field values."""
    doc = fitz.open(pdf_path)
    filled_count = 0
    total_widgets = 0
    
    for page in doc:
        for widget in page.widgets():
            total_widgets += 1
            fname = widget.field_name
            if fname is None:
                continue
            
            # Check if we have a value for this field
            if fname in field_values:
                val = field_values[fname]
                if val is None or val == "":
                    continue
                
                if widget.field_type == fitz.PDF_WIDGET_TYPE_CHECKBOX:
                    if isinstance(val, bool) and val:
                        widget.field_value = True
                        widget.update()
                        filled_count += 1
                elif widget.field_type == fitz.PDF_WIDGET_TYPE_RADIOBUTTON:
                    if isinstance(val, bool) and val:
                        widget.field_value = True
                        widget.update()
                        filled_count += 1
                elif widget.field_type == fitz.PDF_WIDGET_TYPE_COMBOBOX:
                    widget.field_value = str(val)
                    widget.update()
                    filled_count += 1
                elif widget.field_type == fitz.PDF_WIDGET_TYPE_TEXT:
                    widget.field_value = str(val)
                    widget.update()
                    filled_count += 1
                elif widget.field_type == fitz.PDF_WIDGET_TYPE_SIGNATURE:
                    pass  # Skip signature fields
    
    doc.save(output_path)
    doc.close()
    
    return filled_count, total_widgets


# ============================================================
# MAIN ENTRY POINT
# ============================================================

def main():
    if len(sys.argv) < 3:
        print("Usage: python autofill_state_b_forms.py <form_type> <data_json_path> [output_dir]")
        print(f"Form types: {', '.join(FORMS.keys())}")
        sys.exit(1)
    
    form_type = sys.argv[1]
    data_path = sys.argv[2]
    output_dir = sys.argv[3] if len(sys.argv) > 3 else OUTPUT_DIR
    
    if form_type not in FORMS:
        print(f"Unknown form type: {form_type}")
        print(f"Available: {', '.join(FORMS.keys())}")
        sys.exit(1)
    
    # Load data
    with open(data_path) as f:
        data = json.load(f)
    
    form_config = FORMS[form_type]
    pdf_path = os.path.join(PDF_DIR, form_config["pdf"])
    
    if not os.path.exists(pdf_path):
        print(f"PDF not found: {pdf_path}")
        sys.exit(1)
    
    # Get case number for filename
    case_number = data.get("case_number", "unknown")
    case_number_clean = case_number.replace("/", "-").replace(" ", "_")
    
    output_filename = f"{case_number_clean}_{form_config['output_suffix']}.pdf"
    output_path = os.path.join(output_dir, output_filename)
    
    os.makedirs(output_dir, exist_ok=True)
    
    # Get field mappings
    field_values = get_field_mappings(form_type, data)
    
    # Remove empty values
    field_values = {k: v for k, v in field_values.items() if v is not None and v != "" and v is not False}
    
    # Fill PDF
    filled, total = fill_pdf(pdf_path, output_path, field_values)
    
    print(f"Form: {form_config['table_name']}")
    print(f"PDF: {form_config['pdf']}")
    print(f"Fields filled: {filled}/{total}")
    print(f"Output: {output_path}")
    
    return output_path


if __name__ == "__main__":
    main()
