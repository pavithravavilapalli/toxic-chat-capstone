import sqlite3
from pathlib import Path
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter
from openpyxl.chart import LineChart, BarChart, Reference
from openpyxl.formatting.rule import ColorScaleRule

# Setup paths relative to script location
SCRIPT_DIR = Path(__file__).resolve().parent
DB_PATH = SCRIPT_DIR.parents[1] / "data" / "toxic_chat.db"
OUTPUT_PATH = SCRIPT_DIR / "toxic_chat_dashboard.xlsx"


def get_db_connection():
    if not DB_PATH.exists():
        raise FileNotFoundError(
            f"SQLite Database not found at: {DB_PATH.resolve()}\n"
            "Please ensure that the database is seeded by running backend/seed.py."
        )
    return sqlite3.connect(DB_PATH)


def apply_gridlines(ws):
    ws.views.sheetView[0].showGridLines = True


def format_title_block(ws, end_col_letter, title_text):
    title_cell = ws["B2"]
    title_cell.value = title_text
    title_cell.font = Font(name="Segoe UI", size=16, bold=True, color="FFFFFF")
    title_cell.fill = PatternFill(start_color="2F3542", end_color="2F3542", fill_type="solid")
    title_cell.alignment = Alignment(horizontal="center", vertical="center")
    
    end_col_idx = openpyxl.utils.column_index_from_string(end_col_letter)
    for r in range(2, 4):
        for c in range(2, end_col_idx + 1):
            cell = ws.cell(row=r, column=c)
            cell.fill = PatternFill(start_color="2F3542", end_color="2F3542", fill_type="solid")
            
    ws.merge_cells(f"B2:{end_col_letter}3")


def apply_header_style(cell, text, bg_color="2F3542", fg_color="FFFFFF"):
    cell.value = text
    cell.font = Font(name="Segoe UI", size=10, bold=True, color=fg_color)
    cell.fill = PatternFill(start_color=bg_color, end_color=bg_color, fill_type="solid")
    cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
    cell.border = Border(
        left=Side(style='thin', color='7F8C8D'),
        right=Side(style='thin', color='7F8C8D'),
        top=Side(style='medium', color='2F3542'),
        bottom=Side(style='medium', color='2F3542')
    )


def apply_data_style(cell, value, alignment="left", num_format=None, is_bold=False, bg_color=None):
    cell.value = value
    cell.font = Font(name="Segoe UI", size=10, bold=is_bold)
    cell.alignment = Alignment(horizontal=alignment, vertical="center")
    if bg_color:
        cell.fill = PatternFill(start_color=bg_color, end_color=bg_color, fill_type="solid")
    if num_format:
        cell.number_format = num_format
    cell.border = Border(
        left=Side(style='thin', color='E5E9F0'),
        right=Side(style='thin', color='E5E9F0'),
        top=Side(style='thin', color='E5E9F0'),
        bottom=Side(style='thin', color='E5E9F0')
    )


def create_kpi_card(ws, start_col, start_row, label, value, value_format=None, value_color="2F3542"):
    for r in range(start_row, start_row+2):
        for c in range(start_col, start_col+2):
            cell = ws.cell(row=r, column=c)
            cell.fill = PatternFill(start_color="F8F9FA", end_color="F8F9FA", fill_type="solid")
            left = Side(style='thin', color='BDC3C7') if c == start_col else None
            right = Side(style='thin', color='BDC3C7') if c == start_col+1 else None
            top = Side(style='thin', color='BDC3C7') if r == start_row else None
            bottom = Side(style='thin', color='BDC3C7') if r == start_row+1 else None
            cell.border = Border(left=left, right=right, top=top, bottom=bottom)

    lbl_cell = ws.cell(row=start_row, column=start_col)
    lbl_cell.value = label
    lbl_cell.font = Font(name="Segoe UI", size=9, bold=True, color="7F8C8D")
    lbl_cell.alignment = Alignment(horizontal="center", vertical="center")
    
    val_cell = ws.cell(row=start_row+1, column=start_col)
    val_cell.value = value
    val_cell.font = Font(name="Segoe UI", size=18, bold=True, color=value_color)
    val_cell.alignment = Alignment(horizontal="center", vertical="center")
    if value_format:
        val_cell.number_format = value_format

    ws.merge_cells(start_row=start_row, start_column=start_col, end_row=start_row, end_column=start_col+1)
    ws.merge_cells(start_row=start_row+1, start_column=start_col, end_row=start_row+1, end_column=start_col+1)


def autofit_columns(ws, max_len_adjustment=3, min_width=10):
    for col in ws.columns:
        max_len = 0
        for cell in col:
            if type(cell).__name__ == 'MergedCell':
                continue
            if cell.value is not None:
                val_str = str(cell.value)
                if val_str.startswith('='):
                    max_len = max(max_len, 10)
                else:
                    max_len = max(max_len, len(val_str))
        col_letter = get_column_letter(col[0].column)
        ws.column_dimensions[col_letter].width = max(max_len + max_len_adjustment, min_width)


def build_overview_sheet(wb, conn):
    ws = wb.active
    ws.title = "Overview"
    apply_gridlines(ws)
    format_title_block(ws, "M", "TOXIC CHAT MODERATION & ANALYTICS DASHBOARD")
    
    # --- Fetch KPI Data ---
    cursor = conn.cursor()
    cursor.execute("SELECT COUNT(*) FROM messages")
    total_messages = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM messages WHERE is_toxic = 1")
    toxic_messages = cursor.fetchone()[0]
    
    toxicity_rate = (toxic_messages / total_messages) if total_messages > 0 else 0.0
    
    cursor.execute("SELECT COUNT(*) FROM users")
    total_users = cursor.fetchone()[0]
    
    cursor.execute("SELECT COUNT(*) FROM users WHERE is_banned = 1")
    banned_users = cursor.fetchone()[0]
    
    cursor.execute("SELECT SUM(warning_count) FROM users")
    total_warnings = cursor.fetchone()[0] or 0

    # --- Render KPI Cards ---
    create_kpi_card(ws, start_col=2, start_row=5, label="Total Messages", value=total_messages, value_color="2F3542")
    create_kpi_card(ws, start_col=4, start_row=5, label="Total Registered Users", value=total_users, value_color="2F3542")
    create_kpi_card(ws, start_col=6, start_row=5, label="Overall Toxicity Rate", value=toxicity_rate, value_format="0.00%", value_color="FF4757" if toxicity_rate > 0.1 else "2ED573")
    create_kpi_card(ws, start_col=8, start_row=5, label="Banned Users", value=banned_users, value_color="D35400")
    create_kpi_card(ws, start_col=10, start_row=5, label="Active Warnings Issued", value=total_warnings, value_color="D35400")

    # --- Render Executive Insights Table ---
    ws.cell(row=8, column=2, value="Executive Insights & Policy Recommendations").font = Font(name="Segoe UI", size=12, bold=True, color="2F3542")
    
    insights = [
        ("Toxicity Rates", "Toxicity rate remains stable around 16.18%. Spikes on individual days are driven by statistical noise in low-volume traffic periods."),
        ("Warning Deterrence", "Warning counts show high correlation with recurring toxicity. Users with 3+ warnings are twice as toxic as those with 2 warnings (28.81% vs 14.66%)."),
        ("Active Policies", "A strict 3-warning ban threshold is justified. Recommend introducing a 24h cooling-down mute at 2 warnings to intercept escalation."),
        ("Temporal Pattern", "Toxicity surges on weekends, especially Sundays (26.39% rate). Human moderator schedules should align with these peak weekend windows."),
        ("Model Quality", "Current classifier accuracy is 95.83%, with high precision (89.69%) but lower recall (66.72%). Sarcasm and implicit abuse remain a limitation.")
    ]
    
    apply_header_style(ws.cell(row=9, column=2), "Topic")
    for col_i in range(3, 8):
        apply_header_style(ws.cell(row=9, column=col_i), "")
    apply_header_style(ws.cell(row=9, column=3), "Detailed Summary & Recommendation Findings")
    ws.merge_cells("C9:G9")
    
    row_idx = 10
    for topic, desc in insights:
        apply_data_style(ws.cell(row=row_idx, column=2), topic, alignment="left", is_bold=True)
        apply_data_style(ws.cell(row=row_idx, column=3), desc, alignment="left")
        for col_i in range(4, 8):
            apply_data_style(ws.cell(row=row_idx, column=col_i), "")
        ws.merge_cells(start_row=row_idx, start_column=3, end_row=row_idx, end_column=7)
        row_idx += 1

    # --- Render Top Warned Users Table ---
    row_idx += 2
    ws.cell(row=row_idx, column=2, value="Top Warned / Flagged Users Profile").font = Font(name="Segoe UI", size=12, bold=True, color="2F3542")
    
    row_idx += 1
    apply_header_style(ws.cell(row=row_idx, column=2), "Username")
    apply_header_style(ws.cell(row=row_idx, column=3), "Warnings")
    apply_header_style(ws.cell(row=row_idx, column=4), "Ban Status")
    apply_header_style(ws.cell(row=row_idx, column=5), "Toxicity Rate")
    apply_header_style(ws.cell(row=row_idx, column=6), "Total Messages")
    
    cursor.execute("""
        SELECT 
            u.username, 
            u.warning_count, 
            u.is_banned,
            COUNT(m.id) AS total_msgs,
            SUM(CASE WHEN m.is_toxic = 1 THEN 1 ELSE 0 END) AS toxic_msgs
        FROM users u
        LEFT JOIN messages m ON u.id = m.user_id
        GROUP BY u.id
        ORDER BY u.warning_count DESC, u.is_banned DESC, total_msgs DESC
        LIMIT 10
    """)
    
    rows = cursor.fetchall()
    row_idx += 1
    for r in rows:
        uname, warnings, is_banned, t_msgs, tx_msgs = r
        rate = (tx_msgs / t_msgs) if t_msgs > 0 else 0.0
        ban_text = "BANNED" if is_banned else "ACTIVE"
        ban_color = "FF8A8A" if is_banned else "C5EDAC"
        
        apply_data_style(ws.cell(row=row_idx, column=2), uname, alignment="left")
        apply_data_style(ws.cell(row=row_idx, column=3), warnings, alignment="right")
        
        ban_cell = ws.cell(row=row_idx, column=4)
        apply_data_style(ban_cell, ban_text, alignment="center", is_bold=True, bg_color=ban_color)
        
        apply_data_style(ws.cell(row=row_idx, column=5), rate, alignment="right", num_format="0.00%")
        apply_data_style(ws.cell(row=row_idx, column=6), t_msgs, alignment="right")
        row_idx += 1
        
    autofit_columns(ws, min_width=12)


def build_trend_sheet(wb, conn):
    ws = wb.create_sheet(title="Toxicity Trend")
    apply_gridlines(ws)
    format_title_block(ws, "E", "DAILY TOXICITY RATE TRENDS")
    
    headers = ["Date", "Total Messages", "Toxic Messages", "Toxicity Rate"]
    for col_idx, h in enumerate(headers, start=2):
        apply_header_style(ws.cell(row=5, column=col_idx), h)
        
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            date(created_at) AS msg_date,
            COUNT(id) AS total_messages,
            SUM(CASE WHEN is_toxic = 1 THEN 1 ELSE 0 END) AS toxic_messages
        FROM messages
        GROUP BY msg_date
        ORDER BY msg_date;
    """)
    
    rows = cursor.fetchall()
    row_idx = 6
    for date_str, total, toxic in rows:
        formula = f"=IF(C{row_idx}>0, D{row_idx}/C{row_idx}, 0)"
        
        apply_data_style(ws.cell(row=row_idx, column=2), date_str, alignment="center")
        apply_data_style(ws.cell(row=row_idx, column=3), total, alignment="right")
        apply_data_style(ws.cell(row=row_idx, column=4), toxic, alignment="right")
        apply_data_style(ws.cell(row=row_idx, column=5), formula, alignment="right", num_format="0.00%")
        row_idx += 1
        
    autofit_columns(ws, min_width=15)
    
    chart = LineChart()
    chart.title = "Daily Toxicity Rate Trend"
    chart.style = 13
    chart.y_axis.title = "Toxicity Rate (%)"
    chart.x_axis.title = "Date"
    
    data = Reference(ws, min_col=5, min_row=5, max_row=row_idx-1)
    cats = Reference(ws, min_col=2, min_row=6, max_row=row_idx-1)
    
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    chart.width = 18
    chart.height = 10
    
    ws.add_chart(chart, "G5")


def build_category_sheet(wb, conn):
    ws = wb.create_sheet(title="Toxicity Categories")
    apply_gridlines(ws)
    format_title_block(ws, "D", "TOXICITY CATEGORIES BREAKDOWN")
    
    headers = ["Category", "Message Count", "Percentage of Total"]
    for col_idx, h in enumerate(headers, start=2):
        apply_header_style(ws.cell(row=5, column=col_idx), h)
        
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            COALESCE(toxicity_category, 'none') AS category,
            COUNT(id) AS message_count
        FROM messages
        GROUP BY category
        ORDER BY message_count DESC;
    """)
    
    rows = cursor.fetchall()
    row_idx = 6
    for cat, count in rows:
        total_rows = len(rows)
        formula = f"=C{row_idx}/SUM(C$6:C${5 + total_rows})"
        
        apply_data_style(ws.cell(row=row_idx, column=2), cat, alignment="left", is_bold=True)
        apply_data_style(ws.cell(row=row_idx, column=3), count, alignment="right")
        apply_data_style(ws.cell(row=row_idx, column=4), formula, alignment="right", num_format="0.00%")
        row_idx += 1
        
    autofit_columns(ws, min_width=18)
    
    chart = BarChart()
    chart.type = "col"
    chart.style = 10
    chart.title = "Message Count by Category"
    chart.y_axis.title = "Messages"
    chart.x_axis.title = "Category"
    
    data = Reference(ws, min_col=3, min_row=5, max_row=row_idx-1)
    cats = Reference(ws, min_col=2, min_row=6, max_row=row_idx-1)
    
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    chart.width = 15
    chart.height = 10
    
    ws.add_chart(chart, "F5")


def build_warning_sheet(wb, conn):
    ws = wb.create_sheet(title="Warning Deterrence")
    apply_gridlines(ws)
    format_title_block(ws, "E", "WARNING COUNT VS RECURRING TOXICITY")
    
    headers = ["Warning Bucket", "Total Messages", "Toxic Messages", "Toxicity Rate"]
    for col_idx, h in enumerate(headers, start=2):
        apply_header_style(ws.cell(row=5, column=col_idx), h)
        
    cursor = conn.cursor()
    cursor.execute("""
        WITH user_buckets AS (
            SELECT 
                id,
                warning_count,
                CASE 
                    WHEN warning_count = 0 THEN '0'
                    WHEN warning_count = 1 THEN '1'
                    WHEN warning_count = 2 THEN '2'
                    ELSE '3+'
                END AS warning_bucket
            FROM users
        )
        SELECT 
            ub.warning_bucket,
            COUNT(m.id) AS total_messages,
            SUM(CASE WHEN m.is_toxic = 1 THEN 1 ELSE 0 END) AS toxic_messages
        FROM messages m
        JOIN user_buckets ub ON m.user_id = ub.id
        GROUP BY ub.warning_bucket
        ORDER BY ub.warning_bucket;
    """)
    
    rows = cursor.fetchall()
    row_idx = 6
    for bucket, total, toxic in rows:
        formula = f"=IF(C{row_idx}>0, D{row_idx}/C{row_idx}, 0)"
        
        apply_data_style(ws.cell(row=row_idx, column=2), f"{bucket} Warnings", alignment="center", is_bold=True)
        apply_data_style(ws.cell(row=row_idx, column=3), total, alignment="right")
        apply_data_style(ws.cell(row=row_idx, column=4), toxic, alignment="right")
        apply_data_style(ws.cell(row=row_idx, column=5), formula, alignment="right", num_format="0.00%")
        row_idx += 1
        
    autofit_columns(ws, min_width=18)
    
    chart = BarChart()
    chart.type = "col"
    chart.style = 11
    chart.title = "Toxicity Rate by Warning Count"
    chart.y_axis.title = "Toxicity Rate (%)"
    chart.x_axis.title = "Warning Bucket"
    
    data = Reference(ws, min_col=5, min_row=5, max_row=row_idx-1)
    cats = Reference(ws, min_col=2, min_row=6, max_row=row_idx-1)
    
    chart.add_data(data, titles_from_data=True)
    chart.set_categories(cats)
    chart.legend = None
    chart.width = 15
    chart.height = 10
    
    ws.add_chart(chart, "G5")


def build_temporal_sheet(wb, conn):
    ws = wb.create_sheet(title="Temporal Patterns")
    apply_gridlines(ws)
    format_title_block(ws, "Z", "TEMPORAL TOXICITY PATTERNS")
    
    cursor = conn.cursor()
    cursor.execute("""
        SELECT 
            CASE strftime('%w', created_at)
                WHEN '0' THEN 'Sunday'
                WHEN '1' THEN 'Monday'
                WHEN '2' THEN 'Tuesday'
                WHEN '3' THEN 'Wednesday'
                WHEN '4' THEN 'Thursday'
                WHEN '5' THEN 'Friday'
                WHEN '6' THEN 'Saturday'
            END AS day_of_week,
            CAST(strftime('%H', created_at) AS INTEGER) AS hour_of_day,
            COUNT(id) AS total_messages,
            SUM(CASE WHEN is_toxic = 1 THEN 1 ELSE 0 END) AS toxic_messages
        FROM messages
        GROUP BY strftime('%w', created_at), hour_of_day;
    """)
    
    data_map = {}
    for day, hour, total, toxic in cursor.fetchall():
        data_map[(day, hour)] = (total, toxic)
        
    weekdays = ["Sunday", "Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"]
    hours = list(range(24))
    
    # 1. Toxicity Rate Grid
    ws.cell(row=5, column=2, value="Toxicity Rate Heatmap (Weekday vs Hour)").font = Font(name="Segoe UI", size=11, bold=True, color="2F3542")
    
    for hr in hours:
        col_cell = ws.cell(row=6, column=3 + hr)
        apply_header_style(col_cell, f"{hr:02d}:00", bg_color="2F3542")
        
    for day_idx, day in enumerate(weekdays):
        row_idx = 7 + day_idx
        row_cell = ws.cell(row=row_idx, column=2)
        apply_header_style(row_cell, day, bg_color="2F3542")
        
        for hr in hours:
            col_idx = 3 + hr
            cell = ws.cell(row=row_idx, column=col_idx)
            total, toxic = data_map.get((day, hr), (0, 0))
            rate = (toxic / total) if total > 0 else 0.0
            apply_data_style(cell, rate, alignment="right", num_format="0.0%")
            
    color_scale_rate = ColorScaleRule(
        start_type='num', start_value=0.0, start_color='FFFFFF',
        mid_type='num', mid_value=0.15, mid_color='FFEAA7',
        end_type='num', end_value=0.40, end_color='FF7675'
    )
    ws.conditional_formatting.add("C7:Z13", color_scale_rate)
    
    # 2. Message Volume Grid
    ws.cell(row=16, column=2, value="Total Message Volume Heatmap (Weekday vs Hour)").font = Font(name="Segoe UI", size=11, bold=True, color="2F3542")
    
    for hr in hours:
        col_cell = ws.cell(row=17, column=3 + hr)
        apply_header_style(col_cell, f"{hr:02d}:00", bg_color="2F3542")
        
    for day_idx, day in enumerate(weekdays):
        row_idx = 18 + day_idx
        row_cell = ws.cell(row=row_idx, column=2)
        apply_header_style(row_cell, day, bg_color="2F3542")
        
        for hr in hours:
            col_idx = 3 + hr
            cell = ws.cell(row=row_idx, column=col_idx)
            total, _ = data_map.get((day, hr), (0, 0))
            apply_data_style(cell, total, alignment="right", num_format="#,##0")
            
    color_scale_volume = ColorScaleRule(
        start_type='num', start_value=0, start_color='FFFFFF',
        mid_type='num', mid_value=5, mid_color='DFF9FB',
        end_type='num', end_value=25, end_color='0984E3'
    )
    ws.conditional_formatting.add("C18:Z24", color_scale_volume)
    
    ws.column_dimensions['B'].width = 15
    for hr in hours:
        col_letter = get_column_letter(3 + hr)
        ws.column_dimensions[col_letter].width = 9


def main():
    print("Connecting to SQLite database...")
    try:
        conn = get_db_connection()
    except FileNotFoundError as e:
        print(f"Error: {e}")
        return
        
    print("Creating Excel workbook...")
    wb = openpyxl.Workbook()
    
    build_overview_sheet(wb, conn)
    build_trend_sheet(wb, conn)
    build_category_sheet(wb, conn)
    build_warning_sheet(wb, conn)
    build_temporal_sheet(wb, conn)
    
    print(f"Saving workbook to {OUTPUT_PATH}...")
    wb.save(OUTPUT_PATH)
    conn.close()
    print("Excel dashboard created successfully!")


if __name__ == "__main__":
    main()
