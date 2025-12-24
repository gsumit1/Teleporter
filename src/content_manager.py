"""
Content Manager for Teleporter
Manages content storage in Excel with ID, Timestamp, Title, and Content
"""

import os
import logging
from datetime import datetime
from openpyxl import Workbook, load_workbook
from openpyxl.styles import Font, PatternFill, Alignment

# Set up logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)

EXCEL_FILE = os.path.expanduser("~/Documents/Teleporter_Content.xlsx")
SHEET_NAME = "Content"

class ContentManager:
    """Manages content in Excel file"""
    
    def __init__(self):
        self.excel_file = EXCEL_FILE
        logger.info("Initializing ContentManager with file: %s" % self.excel_file)
        self._init_excel_file()
    
    def _init_excel_file(self):
        """Initialize Excel file with headers if it doesn't exist"""
        if not os.path.exists(self.excel_file):
            logger.info("Excel file not found. Creating new file: %s" % self.excel_file)
            # Create new workbook
            wb = Workbook()
            ws = wb.active
            ws.title = SHEET_NAME
            
            # Add headers
            headers = ["ID", "Timestamp", "Title", "Content"]
            ws.append(headers)
            
            # Style headers
            for col_num, header in enumerate(headers, 1):
                cell = ws.cell(row=1, column=col_num)
                cell.font = Font(bold=True, size=12)
                cell.fill = PatternFill(start_color="4472C4", end_color="4472C4", fill_type="solid")
                cell.font = Font(bold=True, color="FFFFFF")
                cell.alignment = Alignment(horizontal="center", vertical="center")
            
            # Set column widths
            ws.column_dimensions['A'].width = 10
            ws.column_dimensions['B'].width = 20
            ws.column_dimensions['C'].width = 30
            ws.column_dimensions['D'].width = 50
            
            wb.save(self.excel_file)
            logger.info("Created new Excel file with headers")
        else:
            logger.info("Excel file already exists: %s" % self.excel_file)
    
    def add_content(self, title, content):
        """Add new content to Excel file"""
        logger.info("Adding content - Title: '%s', Content length: %d chars" % (title, len(content)))
        wb = load_workbook(self.excel_file)
        ws = wb[SHEET_NAME]
        
        # Get next ID
        next_id = ws.max_row  # Starts from 1 (header) + 1 = 2 for first entry
        logger.info("Next ID will be: %d (max_row: %d)" % (next_id, ws.max_row))
        
        # Add new row
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        ws.append([next_id, timestamp, title, content])
        
        # Style the new row
        row_num = ws.max_row
        for col_num in range(1, 5):
            cell = ws.cell(row=row_num, column=col_num)
            cell.alignment = Alignment(horizontal="left", vertical="top", wrap_text=True)
        
        wb.save(self.excel_file)
        logger.info("Successfully saved content with ID: %d to Excel" % next_id)
        return next_id
    
    def get_all_content(self):
        """Get all content from Excel file"""
        logger.info("Retrieving all content from Excel file: %s" % self.excel_file)
        if not os.path.exists(self.excel_file):
            logger.warning("Excel file does not exist: %s" % self.excel_file)
            return []
        
        wb = load_workbook(self.excel_file)
        ws = wb[SHEET_NAME]
        
        logger.info("Excel file has %d rows (including header)" % ws.max_row)
        
        content_list = []
        for row_num, row in enumerate(ws.iter_rows(min_row=2, values_only=True), start=2):
            if row[0] is not None:  # Skip empty rows
                logger.info("Row %d: ID=%s, Title='%s'" % (row_num, row[0], row[2]))
                content_list.append({
                    'id': row[0],
                    'timestamp': row[1],
                    'title': row[2],
                    'content': row[3]
                })
        
        wb.close()
        logger.info("Retrieved %d content items" % len(content_list))
        return content_list
    
    def get_content_by_id(self, content_id):
        """Get specific content by ID"""
        logger.info("Searching for content with ID: %d" % content_id)
        all_content = self.get_all_content()
        for item in all_content:
            if item['id'] == content_id:
                logger.info("Found content with ID %d: '%s'" % (content_id, item['title']))
                return item
        logger.warning("No content found with ID: %d" % content_id)
        return None
    
    def get_content_by_title(self, title):
        """Get content by title"""
        logger.info("Searching for content with title containing: '%s'" % title)
        all_content = self.get_all_content()
        matching = [item for item in all_content if title.lower() in item['title'].lower()]
        logger.info("Found %d matching items" % len(matching))
        return matching
    
    def update_content(self, content_id, title=None, content=None):
        """Update existing content"""
        wb = load_workbook(self.excel_file)
        ws = wb[SHEET_NAME]
        
        for row_num in range(2, ws.max_row + 1):
            if ws.cell(row=row_num, column=1).value == content_id:
                if title is not None:
                    ws.cell(row=row_num, column=3).value = title
                if content is not None:
                    ws.cell(row=row_num, column=4).value = content
                # Update timestamp
                ws.cell(row=row_num, column=2).value = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                wb.save(self.excel_file)
                return True
        
        wb.close()
        return False
    
    def delete_content(self, content_id):
        """Delete content by ID"""
        wb = load_workbook(self.excel_file)
        ws = wb[SHEET_NAME]
        
        for row_num in range(2, ws.max_row + 1):
            if ws.cell(row=row_num, column=1).value == content_id:
                ws.delete_rows(row_num)
                wb.save(self.excel_file)
                return True
        
        wb.close()
        return False
    
    def get_excel_path(self):
        """Get the path to the Excel file"""
        return self.excel_file
