# Groww Fee Explanation Agent

An intelligent n8n-based agent that explains financial fees for common user actions on Groww. The agent uses only official sources, asks clarifying questions, generates precise bullet-point explanations with citations, and performs MCP actions (notes entry, email draft, audit logging).

## Overview

This system provides automated fee explanations for Groww's brokerage and SIP services. It scrapes official fee information, processes user queries, and generates clean, factual explanations with proper citations.

## Architecture

The system consists of **2 main n8n workflows**:

1. **Main Orchestration** (`1-main-orchestration.json`) - Handles user interaction, data retrieval, processing, and coordinates MCP actions
2. **MCP Actions** (`2-mcp-actions.json`) - Executes notes entry, email draft creation, and audit logging

### Data Scraping

Fee data is scraped locally using a Python scraper (`scraper/scrape_fee_data.py`) and embedded directly into the Main Orchestration workflow. The scraper extracts fee information from Groww's official pricing pages.

## Scenarios Covered

The agent handles two main scenarios with comprehensive fee explanations:

### 1. Brokerage Charges

Covers all brokerage-related fees for trading on Groww:

- **Account Opening**: ₹0 for trading & demat account opening
- **Account Maintenance**: ₹0 annual maintenance charges
- **Equity Brokerage**: ₹200 or 1% per executed order, whichever is lower, minimum ₹5
- **STT (Securities Transaction Tax)**: 0.025% on SELL for intraday, 0.1% on SELL for delivery
- **Stamp Duty**: 0.003% on BUY for intraday, 0.015% on BUY for delivery
- **Exchange Transaction Charges**: NSE: 0.00297%, BSE: 0.00375% on BUY/SELL
- **SEBI Turnover Charges**: 0.0001% on BUY/SELL
- **DP Charges**: ₹0 for BUY, Depository: ₹3.5 (male) and ₹3.25 (female), Groww: ₹16.5 (₹0 for < ₹100 debit value) on SELL
- **GST**: 18% on brokerage, DP charges, exchange transaction charges, and other applicable charges
- **Auto Square-off Charges**: ₹50 per position for open intraday positions
- **Delayed Payment Charges**: 0.05% per day (inclusive of GST), simple interest, compounded monthly
- **Other Charges**: Demat/Remat, Failed Demat Transactions, Physical CMR, Inter-settlement charges, DDPI charges

**Source URLs (5 URLs):**
1. https://groww.in/pricing/stocks
2. https://groww.in/pricing/futures-and-options
3. https://groww.in/pricing/mutual-funds
4. https://groww.in/help/stocks,-f&o,-ipo-&-mtf/sx-demat-account/how-much-does-groww-charge-for-stocks-1
5. https://groww.in/help/stocks,-f&o,-ipo-&-mtf/sx-margin/what-are-dp-charges-depository-participant-charges-1

### 2. SIP Cancellation

Covers SIP (Systematic Investment Plan) cancellation process and related fees:

- **SIP Cancellation Process**: Step-by-step instructions for canceling SIPs on Groww
- **Cancellation Fees**: Information about any fees associated with SIP cancellation
- **Mandate Information**: Details about SIP mandate setup and cancellation
- **Timing Considerations**: When cancellations take effect and processing time

**Source URLs (3 URLs):**
1. https://groww.in/help/mutual-funds/mf-sip/how-to-cancel-my-sip
2. https://groww.in/blog/how-to-cancel-a-mutual-fund-sip
3. https://www.news18.com/business/savings-and-investments/cancel-sip-groww-zerodha-coin-amc-online-systematic-investment-plan-9182691.html

**Total Source URLs: 8** (5 for brokerage, 3 for SIP cancellation)

## Setup Instructions

### Prerequisites
- n8n instance (self-hosted or cloud)
- Gmail account for email drafts (or SMTP configuration)
- Python 3.x (for local data scraping)

### Step 1: Scrape Fee Data

1. Navigate to the `scraper` directory:
   ```bash
   cd scraper
   ```

2. Install Python dependencies:
   ```bash
   pip install -r requirements.txt
   ```

3. Run the scraper:
   ```bash
   python scrape_fee_data.py
   ```

4. Generate n8n workflow code:
   ```bash
   python upload_to_n8n.py
   ```

This will update the Main Orchestration workflow with the scraped data embedded.

### Step 2: Import Workflows into n8n

1. Open your n8n instance
2. Go to **Workflows** → **Import from File**
3. Import the workflows:
   - `workflows/1-main-orchestration.json`
   - `workflows/2-mcp-actions.json`

### Step 3: Configure Workflows

#### Main Orchestration Workflow

1. Open `1-main-orchestration.json` in n8n
2. Configure the **Execute MCP Actions** node:
   - Set `workflowId` to match your MCP Actions workflow ID
   - To find the workflow ID: Open the MCP Actions workflow in n8n, check the URL (e.g., `https://your-n8n.com/workflow/123` → ID is `123`)
3. **Activate** the workflow

#### MCP Actions Workflow

1. Open `2-mcp-actions.json` in n8n
2. Configure email settings:
   - **Create Email Draft (Gmail)** node:
     - Set up Gmail OAuth2 credentials
     - Update recipient email: Change `support@example.com` to your actual support email
     - Ensure `send: false` to create drafts only
3. **Activate** the workflow

### Step 4: Run the Workflow

1. Open the Main Orchestration workflow
2. Click **Execute Workflow** (Manual Trigger)
3. Provide input:
   ```json
   {
     "scenario": "brokerage",
     "userQuery": "What are the brokerage charges?",
     "userAnswers": {
       "productType": "stocks"
     }
   }
   ```
4. The workflow will:
   - Load embedded fee data
   - Generate clarifying questions (if needed)
   - Process the query and generate bullet points
   - Create notes entry, email draft, and audit log

## Output Format

### Email Draft
- **Subject**: "Fee Explanation: Brokerage - Groww"
- **Body**: Clean, numbered list of fee details with sources listed at the bottom
- **Format**: Plain text, no HTML, no excessive separators

### Notes Entry
Stored in workflow staticData with structure:
```json
{
  "date": "2025-12-17",
  "scenario": "brokerage",
  "bullets": ["...", "..."],
  "links": ["https://...", "https://..."],
  "lastChecked": "14:49:35 17th Dec, 2025"
}
```

### Audit Log
Stored in workflow staticData with structure:
```json
{
  "who": "user",
  "when": "2025-12-17T14:49:35Z",
  "what": "Fee explanation generated for brokerage scenario",
  "metadata": {...}
}
```

## How MCP Actions Are Approval-Gated

The MCP Actions workflow implements an **approval gating mechanism** to ensure all actions are reviewed before execution:

### Approval Flow

1. **Approval Preview Builder**: Before executing any MCP actions, the workflow creates a preview showing:
   - **Notes Entry**: Details about the fee explanation that will be saved (date, scenario, bullet count)
   - **Email Draft**: Subject line and recipient for the email draft
   - **Audit Log**: Description of the audit trail entry
   - **Explanation Summary**: Scenario, last checked timestamp, bullet count, and source count

2. **Approval Gate**: The approval gate node:
   - Logs the approval preview to n8n execution logs
   - Displays all actions that will be executed
   - Shows a summary of the explanation being processed
   - Currently auto-approves and logs the approval (in production, this can be configured for manual approval)

3. **Action Execution**: Only after approval:
   - **Notes Entry**: Appended to workflow staticData with structured format
   - **Email Draft**: Created in Gmail (as draft, not sent)
   - **Audit Log**: Entry logged to workflow staticData

### Approval Preview Example

When the workflow reaches the approval gate, you'll see in the execution logs:

```
=== MCP ACTIONS APPROVAL PREVIEW ===
The following actions will be executed:
1. Append fee explanation to notes file
2. Create email draft to support/advisor
3. Log audit trail entry

Scenario: brokerage
Bullets: 6
Sources: 5
=== PROCEEDING WITH APPROVED ACTIONS ===
```

### Configuration

- **Auto-Approval**: Currently configured to auto-approve and log (for development/testing)
- **Manual Approval**: Can be configured to use n8n's Approval node for manual review
- **Approval Logging**: All approvals are logged with timestamp and approval note

This ensures transparency and control over all MCP actions before they are executed.

## Key Features

- **Facts-Only**: All information from official sources only
- **Structured Output**: ≤6 bullet points per scenario with citations
- **Clean Formatting**: Human-readable dates, numbered lists, no excessive separators
- **MCP Actions**: Notes entry, email draft, and audit logging
- **Approval Gating**: All MCP actions require approval preview and logging before execution

## File Structure

```
/MCP - Fee Project/
├── workflows/
│   ├── 1-main-orchestration.json      # Main workflow (with embedded data)
│   └── 2-mcp-actions.json             # MCP actions workflow
├── scraper/
│   ├── scrape_fee_data.py              # Python scraper script
│   ├── upload_to_n8n.py                # Generates n8n workflow code
│   ├── requirements.txt                # Python dependencies
│   └── data/
│       └── fee-data.json               # Scraped fee data (generated)
├── examples/
│   ├── notes-entry-example.txt         # Example of saved notes entry
│   └── email-draft-example.txt         # Example of email draft format
├── sources/
│   └── source-urls.txt                 # List of all 8 source URLs
└── README.md                           # This file
```

## Data Refresh

To update fee data:

1. Run the scraper:
   ```bash
   cd scraper
   python scrape_fee_data.py
   python upload_to_n8n.py
   ```

2. Re-import `1-main-orchestration.json` into n8n

3. The workflow will automatically use the new data

**When to refresh:**
- When Groww updates their pricing pages
- Periodically (weekly/monthly) to ensure data freshness

## Troubleshooting

### No Data Available
- **Problem**: "Load Stored Data" shows `dataAvailable: false`
- **Solution**: The data is embedded in the workflow. Re-import `1-main-orchestration.json` after running the scraper

### Email Format Issues
- **Problem**: Email shows "=" prefixes or garbled text
- **Solution**: Ensure you've imported the latest workflow versions with cleanup code

### Workflow Not Found (404)
- **Problem**: "Execute MCP Actions" returns 404
- **Solution**: Set the correct `workflowId` in the Execute MCP Actions node

### No Bullets Generated
- **Problem**: RAG Processor shows empty bullets
- **Solution**: Check that data is loaded (should show `dataCount: 8` in Load Stored Data output)

## Security & Compliance

- **No PII**: User queries don't collect personal information
- **Email Drafts Only**: Emails are created as drafts, never auto-sent
- **Audit Trail**: All actions are logged for compliance
- **Official Sources Only**: All fee information sourced from official Groww pages
- **No Recommendations**: Facts-only, no advice or comparisons

## License

This project is for demonstration purposes. Ensure compliance with Groww's terms of service when scraping their website.
