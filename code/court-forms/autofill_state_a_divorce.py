#!/usr/bin/env python3
"""
State A Divorce Packet Auto-Fill System
Fills official State A court PDFs from Airtable record data.
Supports: Property Statement, Parenting Plan A&B, Dissolution Judgment,
          Certificate of Dissolution, Affidavit, Income Withholding,
          Doc Exchange, and 5 Addendum forms.
"""

import fitz
import json
import sys
import os
import argparse
from datetime import datetime, date

# ============================================================
# FORM DEFINITIONS
# ============================================================
TABLE_FORMS = {
    "property": ["property"],
    "parenting": ["parenting_a", "parenting_b", "addendum_b", "addendum_med", "addendum_other", "addendum_vision", "addendum_dv"],
    "dissolution": ["dissolution", "certificate", "affidavit"],
    "income_wh": ["income_wh"],
    "doc_exchange": ["doc_exchange"],
    "income_expenses": ["income_expenses"],
}

FORM_PDFS = {
    "property": "CCFC136StatementOfProperty.pdf",
    "parenting_a": "CCFC179ParentingPlanPartA.pdf",
    "parenting_b": "Copy of CCFC181ParentingPlanPartB.pdf",
    "addendum_b": "Copy of CCFC182AddendumToPartB.pdf",
    "addendum_med": "Copy of CCFC184AddendumPartBMedExpenses.pdf",
    "addendum_other": "Copy of CCFC185AddendumPartBOtherExpenses.pdf",
    "addendum_vision": "Copy of CCFC186AddendumPartBVisionInsurance.pdf",
    "addendum_dv": "Copy of CCFC243AddendumPartADomesticViolence.pdf",
    "dissolution": "Copy of CCFC187DissolutionJudgment819.pdf",
    "certificate": "Copy of CertificateofDissolution.pdf",
    "affidavit": "Copy of CCFC194 - Affidavit for Judgment.pdf",
    "income_wh": "Copy of IncomeWHSupport.pdf",
    "doc_exchange": "Copy of MandatoryDocExchangeComplForm.pdf",
    "income_expenses": "Copy of CCFC135IncomeExpenses.pdf",
}

# ============================================================
# FIELD MAPPINGS: PDF field name -> Airtable field or expression
# ============================================================
# Prefix legend:
#   __case.X        = get field X from case record
#   __pet.X         = get field X from petitioner/mother contact
#   __resp.X        = get field X from respondent/father contact  
#   __contact.X     = get field X from single contact
#   __cb:field      = check box if field is truthy
#   __cb:field=val  = check box if field equals val
#   __cb_expr:field = check box if field has any value
#   __cb_false:X    = never check
#   __cb_comm:X     = check if X is in Communication Methods
#   __money:field   = format as currency
#   __str:field     = convert to string
#   __today         = today's date
#   __concat:f1|sep|f2|sep|f3  = concatenate fields with separators
#   __children.N.name/age = parse Children Names and Ages
#   __placeholder:X = placeholder (skip)
#   plain string    = direct field name from record

FIELD_MAPS = {
    # DISSOLUTION JUDGMENT
    "dissolution": {
        "First": "Petitioner First", "First_2": "Petitioner Middle",
        "Text2": "Petitioner Last", "Text2A": "Petitioner Suffix",
        "FirstA": "Respondent First", "First_2A": "Respondent Middle",
        "Text1A": "Respondent Last", "Text1": "Respondent Suffix",
        "Case No": "__case.Case Number", "Division No": "__case.Division",
        "As used herein Wife refers to Petitioner and Husband refers to Respondent": "__cb:Wife Refers To=Petitioner",
        "As used herein Husband refers to Petitioner and Wife refers to Respondent": "__cb:Wife Refers To=Respondent",
        "Respondent remains in default as to the pleadings": "__cb:Respondent in Default",
        "Petitioner appears in": "__cb:Petitioner Appears In Person",
        "Petitioner appears by": "__cb:Petitioner Appears By Attorney",
        "Respondent appears in": "__cb:Respondent Appears In Person",
        "Respondent appears by": "__cb:Respondent Appears By Attorney",
        "Guardian ad Litem": "__cb:GAL Appears In Person",
        "Third Party": "Third Party Name",
        "Cause submitted upon": "__cb:Cause on Petitioner Affidavit",
        "Cause submitted upon_2": "__cb:Cause on Respondent Affidavit",
        "The last four digits of Petitioners Social Security Number are": "Petitioner SSN Last 4",
        "Respondents Social Security Number are": "Respondent SSN Last 4",
        "Respondent is not on active duty in the armed services of the United States now or any time": "__cb:Respondent Not Active Military",
        "Respondent is on active duty in the armed services of the United States but has waived his or": "__cb:Respondent Active Military Waived",
        "The court has personal jurisdiction over Respondent": "__cb:Court Has Personal Jurisdiction",
        "The court does not have personal jurisdiction over Respondent": "__cb:Court No Personal Jurisdiction",
        "Petitioner has been a resident of the State of State A for at least ninety 90 days immediately": "__cb:Petitioner State A Resident 90 Days",
        "Respondent has been a resident of the State of State A for at least ninety 90 days": "__cb:Respondent State A Resident 90 Days",
        "The parties were married on": "Marriage Date",
        "in": "Marriage Location",
        "The parties separated on or about": "Separation Date",
        "There are no unemancipated children born or adopted of the marriage": "__cb:No Unemancipated Children",
        "There isare": "__cb:Has Unemancipated Children",
        "unemancipated living children born or adopted of the marriage": "Number of Children",
        "Name of ChildRow1": "__children.0.name", "Childs AgeRow1": "__children.0.age",
        "Name of ChildRow2": "__children.1.name", "Childs AgeRow2": "__children.1.age",
        "Name of ChildRow3": "__children.2.name", "Childs AgeRow3": "__children.2.age",
        "Name of ChildRow4": "__children.3.name", "Childs AgeRow4": "__children.3.age",
        "Name of ChildRow5": "__children.4.name", "Childs AgeRow5": "__children.4.age",
        "Name of ChildRow6": "__children.5.name", "Childs AgeRow6": "__children.5.age",
        "No maintenance is to be paid to Petitioner by Respondent This order is not subject to": "__cb:Maintenance to Petitioner=None - not subject to modification",
        "Respondent is ordered to pay to Petitioner the sum of": "__cb:Maintenance to Petitioner=Ordered",
        "per month as and for": "Maint to Pet Duration",
        "subject to modification": "Maint to Pet Modifiable",
        "Additional terms": "Maint to Pet Additional Terms",
        "The court lacks jurisdiction to enter any orders with respect to maintenance of Petitioner": "__cb:Maintenance to Petitioner=Court lacks jurisdiction",
        "No maintenance is to be paid to Respondent by Petitioner  This order is not subject to": "__cb:Maintenance to Respondent=None - not subject to modification",
        "Petitioner is ordered to pay to Respondent the sum of": "__cb:Maintenance to Respondent=Ordered",
        "per month as and for_2": "Maint to Resp Duration",
        "subject to modification_2": "Maint to Resp Modifiable",
        "Additional terms_2": "Maint to Resp Additional Terms",
        "The court lacks jurisdiction to enter any orders with respect to maintenance of Respondent": "__cb:Maintenance to Respondent=Court lacks jurisdiction",
        "Income withholding order shall be prepared by the obligee and issued by the Circuit Clerk upon": "__cb:Wage Assignment for Maintenance",
        "The court does NOT have jurisdiction as defined in the Uniform Child Custody Jurisdiction and": "__cb:Court No Custody Jurisdiction",
        "The court has jurisdiction as defined in the Uniform Child Custody Jurisdiction and": "__cb:Court Has Custody Jurisdiction",
        "Enforcement Act 452700 RSMo et seq over the custody arrangements of the children": "Part A Exhibit Number",
        "The court orders the provisions of Part B of the parenting plan marked exhibit": "Part B Exhibit Number",
        "found to be not unconscionable Said separation agreement is incorporated herein and the parties": "__cb:Separation Agreement",
        "The parties have entered into a separation agreement marked exhibit": "Separation Agreement Exhibit",
        "and marital debt are divided in exhibit": "Property Division Exhibit",
        "24": "__cb:All Property Divided",
        "Wife is granted restoration of her MaidenFormer name of": "__cb:Name Change Restored",
        "New Full Name": "Maiden Former Name",
        "Other orders are as per the attached Exhibit Number": "__cb:Other Orders",
        "Court costs are to be paid from the court cost deposits previously posted": "__cb:Court Costs from Deposit",
        "Court costs are waived": "__cb:Court Costs Waived",
        "We the undersigned parties do hereby acknowledge receipt of the findings and": "__cb:Waive Rehearing",
        "Attorneys NameBar  PRINTED": "Petitioner Attorney Name",
        "Street": "Petitioner Attorney Street",
        "City": "__concat:Petitioner Attorney City|, |Petitioner Attorney State| |Petitioner Attorney Zip",
        "Telephone Number": "Petitioner Attorney Phone",
        "Attorneys NameBar  PRINTED_2": "Respondent Attorney Name",
        "Street_2": "Respondent Attorney Street",
        "City_2": "__concat:Respondent Attorney City|, |Respondent Attorney State| |Respondent Attorney Zip",
        "Telephone Number_2": "Respondent Attorney Phone",
        "Attorneys NameBar  PRINTED_3": "GAL Attorney Name",
        "Street_3": "GAL Attorney Street",
        "City_3": "__concat:GAL Attorney City|, |GAL Attorney State| |GAL Attorney Zip",
        "Telephone Number_3": "GAL Attorney Phone",
        "Pet Attorney Fees Amount": "__money:Pet Attorney Fees Amount",
        "Resp Attorney Fees Amount": "__money:Resp Attorney Fees Amount",
    },

    # CERTIFICATE OF DISSOLUTION
    "certificate": {
        "Text1": "__case.Case Number", "Text2": "__case.Court Name",
        "Text3": "Petitioner First", "Text4": "Petitioner Middle", "Text5": "Petitioner Last",
        "Text6": "Respondent First", "Text7": "Respondent Middle", "Text8": "Respondent Last",
        "Text9": "Marriage Date", "Text10": "Marriage Location", "Text11": "Separation Date",
        "Text12": "Certificate - Petitioner DOB", "Text13": "Certificate - Petitioner Birthplace",
        "Text14": "Certificate - Petitioner Race", "Text15": "Certificate - Petitioner Address",
        "Text16": "__str:Certificate - Times Pet Married",
        "Text17": "Certificate - Respondent DOB", "Text18": "Certificate - Respondent Birthplace",
        "Text19": "Certificate - Respondent Race", "Text20": "Certificate - Respondent Address",
        "Text21": "__str:Certificate - Times Resp Married",
        "Text22": "__str:Certificate - Number of Children Under 18",
        "Text23": "Children Names and Ages", "Text24": "Petitioner Attorney Name",
    },

    # AFFIDAVIT
    "affidavit": {
        "First": "Petitioner First", "Middle": "Petitioner Middle",
        "Last": "Petitioner Last", "JrSrIII": "Petitioner Suffix",
        "First_2": "Respondent First", "Middle_2": "Respondent Middle",
        "Last_2": "Respondent Last", "JrSrIII_2": "Respondent Suffix",
        "Case No": "__case.Case Number", "Division No": "__case.Division",
        "I am the PetitionerPlaintiff": "__cb:always",
        "undefined": "Affidavit Text",
    },

    # DOC EXCHANGE
    "doc_exchange": {
        "Text1": "__pet.Contact Name", "Text2": "__case.Case Number",
        "Text3": "__resp.Last Name", "Text4": "__case.Division",
        "Text5": "Date Documents Exchanged",
        "Check Box2": "__cb:Federal Tax Returns", "Check Box3": "__cb:Pay Stubs",
        "Check Box4": "__cb:Statement of Income", "Check Box5": "__cb:Statement of Property",
        "Check Box6": "__cb:Balance of Loans", "Check Box7": "__cb:Real Estate Appraisals",
        "Check Box8": "__cb:Retirement Plan Statements",
        "Check Box9": "__cb:Life Insurance Declarations",
        "Check Box10": "__cb:Health Insurance Cards",
    },

    # INCOME WITHHOLDING
    "income_wh": {
        "Check Box2": "__cb:Order Type=Original", "Check Box3": "__cb:Order Type=Amended",
        "Check Box4": "__cb:Order Type=One-Time Order/Notice", "Check Box5": "__cb:Order Type=Termination",
        "Text9": "Order Date", "Check Box7": "__cb:always",
        "StateTribeTerritory": "State/Tribe", "CITY  CNTY DIST": "City/County/Dist/Tribe",
        "CityCountyDistTribe ST LOUIS COUNTY Order ID": "Court Order Number",
        "Private IndividualEntity CSE Agency Case ID": "CSE Agency Case ID",
        "RE 1": "Obligor Name", "RE 2": "Obligor SSN",
        "undefined_3A": "Custodial Parent Name",
        "Childrens Names Last First Middle 1": "Child 1 Name",
        "Childrens Birth Dates 1": "Child 1 DOB",
        "Childrens Names Last First Middle 2": "Child 2 Name",
        "Childrens Birth Dates 2": "Child 2 DOB",
        "1_2": "Child 3 Name", "Childrens Birth Dates 3": "Child 3 DOB",
        "2_2": "Child 4 Name",
        "Text10": "__money:Current Support Amount", "Text11": "Current Support Per",
        "Text12": "Current Support Begin Date",
        "Check Box24": "__cb:Arrears Greater Than 12 Weeks",
        "Text14": "__money:Past Due Support Amount", "Text15": "Past Due Support Per",
        "Text16": "Past Due Support Begin Date",
        "Text17": "__money:Medical Support Current", "Text18": "Medical Support Per",
        "Text19": "Medical Support Begin Date",
        "Text20": "__money:Medical Support Past Due", "Text21": "Medical Past Due Per",
        "Text23": "__money:Spousal Support Current",
        "Text26": "__money:Spousal Past Due Amount",
        "Text29": "__money:Other Amount", "Text30": "Other Amount Per",
        "Text13": "__money:Total Amount to Withhold",
        "Text32": "Make Payable To", "undefined_6": "Send Payment To Address",
        "Employer FEIN": "FIPS Code", "SSN": "Remittance ID",
        "Text33": "Obligor Work State",
        "Document Tracking ID": "Document Tracking ID",
        "To EmployerIncome Withholder If you have questions contact": "Issuing Agency Contact",
        "by phone": "Issuing Agency Phone", "by fax": "Issuing Agency Fax",
        "by email or website": "Issuing Agency Email",
        "Text24": "__str:Withholding Limit Percent",
        # State A Addendum page 5
        "undefined_12": "__case.Case Number",
        "J I IVD or MACSS Number": "CSE Agency Case ID",
        "Division Number": "__case.Division",
        "Name": "Obligor Name", "Date of Birth": "Obligor DOB",
        "Social Security Number": "Obligor SSN",
        "Name_2": "Obligee Name", "Date of Birth_2": "Obligee DOB",
    },

    # PARENTING PLAN PART A
    "parenting_a": {
        "Mother": "__pet.Contact Name", "Father": "__resp.Contact Name",
        "Case Number": "__case.Case Number", "Text1": "__case.Division",
        "Part A of this parenting plan applies to": "Child 1 Name",
        "1a": "Child 2 Name", "2": "Child 3 Name", "3": "Child 4 Name",
        "4": "Child 5 Name", "5": "Child 6 Name",
        "Mother is the petitionerplaintiff Father is the respondentdefendant": "__cb:Designation of Parties=Mother petitioner/Father respondent",
        "Father is the petitionerplaintiff Mother is the respondentdefendant": "__cb:Designation of Parties=Father petitioner/Mother respondent",
        "The State of State A is the plaintiff Mother and Father are the defendants": "__cb:Designation of Parties=State plaintiff/Both defendants",
        "Mother and Father  Joint Legal Custody": "__cb:Legal Custody=Joint Legal Custody",
        "Mother  Sole Legal Custody to Mother": "__cb:Legal Custody=Sole Legal Custody to Mother",
        "Father  Sole Legal Custody to Father": "__cb:Legal Custody=Sole Legal Custody to Father",
        "Third Party  Sole Legal Custody to Third Party": "__cb:Legal Custody=Sole Legal Custody to Third Party",
        "share joint legal custody because 1": "Sole Custody Reason",
        "Third Party has sole legal and sole physical custody of the children  Major decisions": "Third Party Name",
        "All exchanges shall occur at the childrens school or child care provider If the children are not": "__cb:Exchange Location=School/Child Care",
        "All exchanges shall occur at the Mothers Residence": "__cb:Exchange Location=Mothers Residence",
        "All exchanges shall occur at the Fathers Residence": "__cb:Exchange Location=Fathers Residence",
        "All exchanges shall occur at the residence of the parent whose custody period is ending": "__cb:Exchange Location=Ending Custody Parent Residence",
        "All exchanges shall occur at": "__cb:Exchange Location=Custom Location",
        "undefined_2": "Custom Exchange Location",
        "Joint Physical Custody Using Mothers Address  It is in the best interest of the children": "__cb:Physical Custody=Joint at Mothers Address",
        "Joint Physical Custody Using Fathers Address  It is in the best interest of the children": "__cb:Physical Custody=Joint at Fathers Address",
        "Sole Physical Custody to Mother and Visitation to Father  It is in the best interests of": "__cb:Physical Custody=Sole to Mother - Visitation to Father",
        "Sole Physical Custody to Father and Visitation to Mother  It is in the best interests": "__cb:Physical Custody=Sole to Father - Visitation to Mother",
        "Sole Physical Custody to Mother and Supervised Visitation to Father  It is in the best": "__cb:Physical Custody=Sole to Mother - Supervised Visitation to Father",
        "childrens physical health or impair their emotional development because": "Supervised Visitation Reason",
        "undefined_4": "Supervised By",
        "Other Custody Provisions for example Third Party Custody or Sole physical with no": "__cb:Physical Custody=Other",
        "visitation 1": "Other Custody Detail",
        "If the parties do not agree on the interpretation of this Parenting Plan they shall submit the dispute to a mediator chosen by them for nonbinding mediation In the event they are not able to agree on a mediator they shall each select a mediator from the list of approved mediators maintained by the St Louis County Family Court and the two mediators shall determine who shall mediate the case The parents are to make a good faith effort to resolve their disagreement In the event that the parents cannot resolve the dispute by mediation they may submit the issue to the Court through appropriate proceedings Additional dispute resolution procedures are as follows": "Additional Dispute Resolution",
        "to parenting plan marked as exhibits": "Additional Provisions Exhibit",
        "Mother_2": "__pet.Contact Name", "Father_2": "__resp.Contact Name",
        "definitions below 1": "Week 1 Schedule",
        "No specific weeks will be set aside for vacations": "__cb:Vacation No Specific Weeks",
        "The parents will have physical custody of the children for alternating weeks during the summer": "__cb:Vacation Alternating Weeks",
        "Each parent may designate": "__cb_expr:Vacation Designated Weeks",
        "day of classes for the first child to begin classes for the school year": "__str:Vacation Designated Weeks",
        "Other Vacation Provisions": "__cb_expr:Other Vacation Provisions",
        "1": "Other Vacation Provisions",
        "holiday schedule takes precedence 1": "Holiday Schedule",
        "undefined": "Special Occasions Schedule",
    },

    # PARENTING PLAN PART B
    "parenting_b": {
        "Mother": "__pet.Contact Name", "Father": "__resp.Contact Name",
        "Case Number": "__case.Case Number", "Exhibit Number": "Exhibit Number",
        "Part B of this parenting plan applies to": "Child 1 Name",
        "1": "Child 2 Name", "2": "Child 3 Name", "3": "Child 4 Name",
        "4": "Child 5 Name", "5": "Child 6 Name",
        "Neither party is required to maintain medical insurance for the benefit of the children A medical": "__cb:Medical Insurance=Neither required",
        "Father shall maintain and pay for the cost of medical insurance with comparable or better": "__cb:Medical Insurance=Father provides",
        "included on Line 6c of Form 14 is": "__money:Medical Insurance Cost",
        "Mother shall maintain and pay for the cost of medical insurance with comparable or better": "__cb:Medical Insurance=Mother provides",
        "Neither party is required to maintain dental insurance for the benefit of the children A dental": "__cb:Dental Insurance=Neither required",
        "Father shall maintain and pay for the cost of dental insurance with comparable or better benefits": "__cb:Dental Insurance=Father provides",
        "included on Line 6c of Form 14 is_3": "__money:Dental Insurance Cost",
        "Mother shall maintain and pay for the cost of dental insurance with comparable or better": "__cb:Dental Insurance=Mother provides",
        "The person receiving support will pay all reasonable and necessary medical and dental": "__cb:Uncovered Medical Payment=Equal by parents",
        "the person receiving support for": "__str:Reimbursement Percent",
        "Uncovered medical and dental expenses are not divided between the parents pursuant to": "__cb:Uncovered Medical Payment=Not divided per RSMo 454.603",
        "There are no reasonable workrelated child care expenses incurred by the parties": "__cb:Child Care Costs=No work-related child care",
        "The current reasonable workrelated child care costs of the children paid by Mother directly to": "__cb:Child Care Costs=Mother pays provider directly",
        "the child care provider are": "__money:Child Care Monthly Amount",
        "The current reasonable workrelated child care costs of the children paid by Father directly to": "__cb:Child Care Costs=Father pays provider directly",
        "Mother will pay all reasonable workrelated child care expenses The cost of reasonable work": "__cb:Child Care Costs=Mother pays all - not in Form 14",
        "Father will pay all reasonable workrelated child care expenses The cost of reasonable work": "__cb:Child Care Costs=Father pays all - not in Form 14",
        "A wage assignment will not issue because a written agreement has been reached between the": "__cb:Method of Payment=Written agreement - direct pay",
        "A wage assignment will not issue because there is good cause not to require immediate income": "__cb:Method of Payment=No withholding - good cause direct",
        "A wage assignment will be prepared by the person receiving support and issued by the Circuit": "__cb:Method of Payment=Wage assignment - issued by clerk",
        "Yes The courtordered child support is the same as the presumed child support amount The": "__cb:Child Support Pursuant to Form 14=Yes - same as presumed",
        "No  The courtordered child support is different from the presumed child support amount After": "__cb:Child Support Pursuant to Form 14=No - different from presumed",
        "support as calculated herein is rebutted as being unjust and inappropriate 1": "Rebuttal Reason",
        "Mother is the Pet": "__cb:Designation - Part B=Mother petitioner/Father respondent",
        "Father is the pet": "__cb:Designation - Part B=Father petitioner/Mother respondent",
        "Mother is the parent paying support Father is referred to as the person receiving support": "__cb:Parent Paying Support=Mother pays",
        "Father is the parent paying support Mother is referred to as the person receiving support": "__cb:Parent Paying Support=Father pays",
        "Six or More Children  The person paying support is to pay to the person receiving support": "__cb_expr:Support Amount - 6 Children",
        "children covered by this parenting plan": "__money:Support Amount - 6 Children",
        "Five Children  The person paying support is to pay to the person receiving support": "__cb_expr:Support Amount - 5 Children",
        "covered by this parenting plan": "__money:Support Amount - 5 Children",
        "Four Children  The person paying support is to pay to the person receiving support": "__cb_expr:Support Amount - 4 Children",
        "covered by this parenting plan_2": "__money:Support Amount - 4 Children",
        "Three Children  The person paying support is to pay to the person receiving support": "__cb_expr:Support Amount - 3 Children",
        "children covered by this parenting plan_2": "__money:Support Amount - 3 Children",
        "Two Children  The person paying support is to pay to the person receiving support": "__cb_expr:Support Amount - 2 Children",
        "covered by this parenting plan_3": "__money:Support Amount - 2 Children",
        "One Child  The person paying support is to pay to the person receiving support": "__cb_expr:Support Amount - 1 Child",
        "covered by this parenting plan_4": "__money:Support Amount - 1 Child",
        "No Child Support  Except as otherwise set forth herein no regular monthly child": "__cb:No Child Support",
        "The first child support payment is due on the date of the entry of the judgment": "__cb:Support Start Date=Date of judgment entry",
        "The first child support payment is due on": "__cb:Support Start Date=Specific date",
        "College Expenses Exhibit": "__cb_expr:College Expenses Exhibit",
        "are on the attached addendums to parenting plan marked as follows": "College Expenses Exhibit",
        "Income Tax Exemptions Exhibit": "__cb_expr:Income Tax Exemptions Exhibit",
        "undefined_2": "Income Tax Exemptions Exhibit",
        "Extraordinary Medical Expenses Exhibit": "__cb_expr:Extraordinary Medical Exhibit",
        "undefined_3": "Extraordinary Medical Exhibit",
        "Other Extraordinary Expenses Exhibit": "__cb_expr:Other Extraordinary Exhibit",
        "undefined_4": "Other Extraordinary Exhibit",
        "Vision Insurance Exhibit": "__cb_expr:Vision Insurance Exhibit",
        "undefined_5": "Vision Insurance Exhibit",
        "Other Exhibit": "__cb_expr:Other Exhibit",
        "undefined_6": "Other Exhibit",
        "1_3": "Other Exhibit Name",
        "undefined_7": "Paragraphs Differing from Form",
    },

    # PROPERTY - uses transform layer for pipe-separated values
    "property": {
        "Petitioners": "__contact.Contact Name",
        "Date": "__today",
        "Respondents": "__resp.Last Name",
        "Case Number": "__case.Case Number",
        "Division": "__case.Division",
        "NAME": "__contact.Contact Name",
    },

    # Addendums share header pattern
    "addendum_b": {
        "Mother": "__pet.Contact Name", "Father": "__resp.Contact Name",
        "Case Number": "__case.Case Number",
    },
    "addendum_med": {
        "Mother": "__pet.Contact Name", "Father": "__resp.Contact Name",
        "Case Number": "__case.Case Number",
    },
    "addendum_other": {
        "Mother": "__pet.Contact Name", "Father": "__resp.Contact Name",
        "Case Number": "__case.Case Number",
    },
    "addendum_vision": {
        "Mother": "__pet.Contact Name", "Father": "__resp.Contact Name",
        "Case Number": "__case.Case Number",
    },
    "addendum_dv": {
        "Mother": "__pet.Contact Name", "Father": "__resp.Contact Name",
        "Case Number": "__case.Case Number",
    },

    # Income & Expenses - uses its own field mapping file
    "income_expenses": {},
}

# ============================================================
# DATA TRANSFORM: Pipe-separated fields → individual PDF fields
# ============================================================
def transform_property_data(record):
    """Split multiline Airtable fields into individual PDF widget fields."""
    out = dict(record)
    
    # Section A: Real Estate (5 rows × 4 columns)
    _split_section(out, "Real Estate Desc", [
        "legal description and name of mortgagor 1",
        "legal description and name of mortgagor 2",
        "legal description and name of mortgagor 3",
        "legal description and name of mortgagor 4",
        "legal description and name of mortgagor 5",
    ])
    _split_section(out, "Real Estate Values", [
        "A Real Estate List any and all interests held in real estate  include legal description and name of mortgagor B Motor Vehicles including all automobiles boats trailers aircraft recreational vehicles and campers and give year make model and serial number and name of mortgagor C Bank Accounts List all checking and savings accounts held either in your name alone or in your name and that of another person Give the name of the institution the names on the account and the account number  Be sure to include here all time deposit etc",
        "Text28", "Text31", "Text34", "Text37",
    ])
    
    # Section B: Motor Vehicles (5 rows × 4 columns)
    _split_section(out, "Motor Vehicles Desc", [
        "and serial number and name of mortgagor 1",
        "and serial number and name of mortgagor 2",
        "and serial number and name of mortgagor 3",
        "and serial number and name of mortgagor 4",
        "and serial number and name of mortgagor 5",
    ])
    _split_section(out, "Motor Vehicles Values", ["B1", "B4", "B7", "B10", "B13"])
    
    # Section C: Bank Accounts (5 rows × 4 columns)
    _split_section(out, "Bank Accounts Desc", [
        "account number  Be sure to include here all time deposit etc 1",
        "account number  Be sure to include here all time deposit etc 2",
        "account number  Be sure to include here all time deposit etc 3",
        "account number  Be sure to include here all time deposit etc 4",
        "account number  Be sure to include here all time deposit etc 5",
    ])
    _split_section(out, "Bank Accounts Values", ["C1", "C4", "C7", "C10", "C13"])
    
    # Section D: Household Goods (5 rows)
    _split_section(out, "Household Goods Desc", [
        "separate property 1", "separate property 2", "separate property 3",
        "separate property 4", "separate property 5",
    ])
    _split_section(out, "Household Goods Values", ["D1", "D4", "D7", "D10", "D13"])
    
    # Section E: Personal Goods (5 rows)
    _split_section(out, "Personal Goods Desc", [
        "amount owed and whether marital or separate property 1",
        "amount owed and whether marital or separate property 2",
        "amount owed and whether marital or separate property 3",
        "amount owed and whether marital or separate property 4",
        "amount owed and whether marital or separate property 5",
    ])
    _split_section(out, "Personal Goods Values", ["E1", "E4", "E7", "E10", "E13"])
    
    # Cash on Hand - direct mapping
    val = out.get("Cash on Hand")
    if val is not None:
        out["CashOnHand"] = format_money(val)
    
    # Section G: Securities (5 rows)
    _split_section(out, "Securities Desc", [
        "if any 1", "if any 2", "if any 3", "if any 4", "if any 5",
    ])
    _split_section(out, "Securities Values", ["G1", "G4", "G7", "G10", "G13"])
    
    # Section H: Life Insurance (5 rows)
    _split_section(out, "Life Insurance Desc", [
        "employer 1", "employer 2", "employer 3", "employer 4", "employer 5",
    ])
    _split_section(out, "Life Insurance Values", ["H1", "H4", "H7", "H10", "H13"])
    
    # Section I: Retirement Plans (5 rows)
    _split_section(out, "Retirement Plans Desc", [
        "concerning the plan if available 1",
        "concerning the plan if available 2",
        "concerning the plan if available 3",
        "concerning the plan if available 4",
        "concerning the plan if available 5",
    ])
    _split_section(out, "Retirement Plans Values", ["I1", "I4", "I7", "I10", "I13"])
    
    # Section J: Trusts (5 rows, description only)
    _split_section(out, "Trusts Desc", [
        "trust instrument 1", "trust instrument 2", "trust instrument 3",
        "trust instrument 4", "trust instrument 5",
    ])
    
    # Page 3: Single text block sections
    _direct_map(out, "Contracts Desc", "performance if any 1")
    _direct_map(out, "Pending Litigation Desc", "L Any Interest in Pending Litigation or Suits yet to be Filed 1")
    _direct_map(out, "Farm Equipment Desc", "nature of the property and its location 1")
    _direct_map(out, "Debts Owed to You Desc", "the debtor any security date of loan and due date if any etc 1")
    _direct_map(out, "Future Interests Desc", "and the present owner 1")
    _direct_map(out, "Partnership Interests Desc", "terms with assets and liabilities 1")
    _direct_map(out, "Other Assets Desc", "Q List Any Other Asset Not Already Listed Herein 1")
    
    # Page 4: Liabilities - Bank Loans (4 rows × 3 columns)
    _split_section(out, "Bank Loans Desc", [
        "lender and the outstanding balance 1",
        "lender and the outstanding balance 2",
        "lender and the outstanding balance 3",
        "lender and the outstanding balance 4",
    ])
    _split_section(out, "Bank Loans Balances", ["A1", "A3", "A7", "A9"])
    
    # Credit Cards (4 rows)
    _split_section(out, "Credit Cards Desc", [
        "credit card 1", "credit card 2", "credit card 3", "credit card 4",
    ])
    _split_section(out, "Credit Cards Balances", ["2B1", "2B3", "2B7", "2B9"])
    
    # Other Debts (4 rows)
    _split_section(out, "Other Debts Desc", ["C 1", "C 2", "C 3", "C 4"])
    _split_section(out, "Other Debts Balances", ["2C1", "2C3", "2C7", "2C9"])
    
    return out


def _split_section(out, airtable_field, pdf_fields):
    """Split a multiline Airtable field into individual PDF widget fields."""
    val = out.pop(airtable_field, "") or ""
    lines = [l.strip() for l in val.split("\n") if l.strip()]
    for i, pdf_field in enumerate(pdf_fields):
        out[pdf_field] = lines[i] if i < len(lines) else ""


def _direct_map(out, airtable_field, pdf_field):
    """Map a single Airtable field to a single PDF field."""
    val = out.pop(airtable_field, "") or ""
    if val:
        out[pdf_field] = val


# ============================================================
# VALUE RESOLUTION ENGINE
# ============================================================
def resolve_value(expr, record, case_data, contact_data, resp_data=None):
    """Resolve a mapping expression to a concrete value."""
    if expr is None:
        return None
    
    if expr == "__today":
        return datetime.now().strftime("%m/%d/%Y")
    
    if expr.startswith("__case."):
        field = expr[7:]
        return case_data.get(field, "")
    
    if expr.startswith("__pet.") or expr.startswith("__contact."):
        field = expr.split(".", 1)[1]
        return contact_data.get(field, "")
    
    if expr.startswith("__resp."):
        field = expr[7:]
        return (resp_data or {}).get(field, "")
    
    if expr.startswith("__cb:"):
        spec = expr[5:]
        if spec == "always":
            return True
        if "=" in spec:
            field, expected = spec.split("=", 1)
            return record.get(field) == expected
        return bool(record.get(spec))
    
    if expr.startswith("__cb_false:"):
        return False
    
    if expr.startswith("__cb_expr:"):
        field = expr[10:]
        val = record.get(field)
        return val is not None and val != "" and val != 0
    
    if expr.startswith("__cb_comm:"):
        method = expr[10:]
        methods = record.get("Communication Methods", [])
        if isinstance(methods, list):
            return method in methods
        return False
    
    if expr.startswith("__money:"):
        field = expr[8:]
        return format_money(record.get(field))
    
    if expr.startswith("__str:"):
        field = expr[6:]
        val = record.get(field)
        return str(val) if val is not None else ""
    
    if expr.startswith("__concat:"):
        parts = expr[9:].split("|")
        result = ""
        for part in parts:
            if part in record or part in case_data or part in contact_data:
                val = record.get(part) or case_data.get(part) or contact_data.get(part, "")
                result += str(val) if val else ""
            else:
                result += part  # literal separator
        return result.strip()
    
    if expr.startswith("__children."):
        parts = expr[11:].split(".")
        idx = int(parts[0])
        attr = parts[1]  # "name" or "age"
        children = parse_children(record.get("Children Names and Ages", ""))
        if idx < len(children):
            return children[idx].get(attr, "")
        return ""
    
    if expr.startswith("__placeholder:"):
        return None
    
    # Direct field reference
    return record.get(expr)

def format_money(val):
    if val is None or val == "":
        return ""
    try:
        num = float(val)
        return f"${num:,.2f}"
    except (ValueError, TypeError):
        return str(val)

def parse_children(text):
    """Parse 'Name, age X' or 'Name, DOB MM/DD/YYYY' lines."""
    if not text:
        return []
    children = []
    for line in text.strip().split("\n"):
        line = line.strip()
        if not line:
            continue
        parts = line.split(",", 1)
        name = parts[0].strip()
        age = parts[1].strip() if len(parts) > 1 else ""
        # Extract just the age number if present
        age_clean = age.replace("age ", "").replace("Age ", "").strip()
        children.append({"name": name, "age": age_clean})
    return children

# ============================================================
# PDF FILLING ENGINE
# ============================================================
def fill_pdf(template_path, output_path, form_key, record, case_data, contact_data, resp_data=None):
    """Fill a single PDF using the field mapping for the given form."""
    mapping = FIELD_MAPS.get(form_key, {})
    
    # For property, also apply the data transform
    if form_key in ("property", "property_statement"):
        record = transform_property_data(record)
    
    doc = fitz.open(template_path)
    filled = 0
    
    for page in doc:
        for widget in page.widgets():
            field_name = widget.field_name
            if field_name not in mapping:
                # Try direct match from record (for transformed property fields)
                if form_key in ("property", "property_statement") and field_name in record:
                    val = record[field_name]
                    if val:
                        widget.field_value = str(val)
                        widget.update()
                        filled += 1
                continue
            
            expr = mapping[field_name]
            value = resolve_value(expr, record, case_data, contact_data, resp_data)
            
            if value is None:
                continue
            
            if isinstance(value, bool):
                if widget.field_type_string == "CheckBox":
                    widget.field_value = "Yes" if value else "Off"
                    widget.update()
                    if value:
                        filled += 1
            elif value != "":
                widget.field_value = str(value)
                widget.update()
                filled += 1
    
    doc.save(output_path)
    doc.close()
    
    total = sum(1 for p in fitz.open(template_path) for _ in p.widgets())
    return filled, total

# ============================================================
# MAIN: Generate all forms for a table
# ============================================================
def generate_for_table(table_key, record, case_data, contact_data, resp_data=None, output_dir=".", pdf_dir="."):
    """Generate all PDFs for a given table type."""
    forms = TABLE_FORMS.get(table_key, [])
    if not forms:
        print(f"Unknown table key: {table_key}")
        return []
    
    case_num = case_data.get("Case Number", "unknown")
    results = []
    
    for form_key in forms:
        pdf_file = FORM_PDFS.get(form_key)
        if not pdf_file:
            print(f"  No PDF template for {form_key}")
            continue
        
        template_path = os.path.join(pdf_dir, pdf_file)
        if not os.path.exists(template_path):
            print(f"  Template not found: {template_path}")
            continue
        
        output_file = f"{case_num}_{form_key}.pdf"
        output_path = os.path.join(output_dir, output_file)
        
        try:
            filled, total = fill_pdf(template_path, output_path, form_key, record, case_data, contact_data, resp_data)
            print(f"  ✅ {form_key}: {filled}/{total} fields filled → {output_file}")
            results.append({"form": form_key, "file": output_file, "filled": filled, "total": total})
        except Exception as e:
            print(f"  ❌ {form_key}: {e}")
            results.append({"form": form_key, "error": str(e)})
    
    return results

def main():
    parser = argparse.ArgumentParser(description="State A Divorce Packet Auto-Fill")
    parser.add_argument("--data", required=True, help="Path to JSON data file")
    parser.add_argument("--table", required=True, help="Table key (property, parenting, dissolution, income_wh, doc_exchange)")
    parser.add_argument("--output", default=".", help="Output directory")
    parser.add_argument("--pdf-dir", default=".", help="Directory containing PDF templates")
    args = parser.parse_args()
    
    with open(args.data) as f:
        data = json.load(f)
    
    record = data.get("record", {})
    case_data = data.get("case", {})
    contact_data = data.get("contact", {})
    resp_data = data.get("respondent", {})
    
    os.makedirs(args.output, exist_ok=True)
    
    pdf_dir = args.pdf_dir if args.pdf_dir != "." else os.path.dirname(os.path.abspath(__file__))
    
    print(f"Generating {args.table} forms for case {case_data.get('Case Number', 'N/A')}...")
    results = generate_for_table(args.table, record, case_data, contact_data, resp_data, args.output, pdf_dir)
    
    # Save results
    with open(os.path.join(args.output, "results.json"), "w") as f:
        json.dump(results, f, indent=2)
    
    total_filled = sum(r.get("filled", 0) for r in results)
    total_fields = sum(r.get("total", 0) for r in results)
    print(f"\nTotal: {total_filled}/{total_fields} fields across {len(results)} forms")

if __name__ == "__main__":
    main()
