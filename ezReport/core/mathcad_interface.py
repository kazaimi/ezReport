import win32com.client
import MathcadPy
from typing import List, Dict, Optional, Any
from pathlib import Path

from ezReport.core.logging_config import get_logger

logger = get_logger(__name__)


class MathcadInterface:
    def __init__(self):
        self.mathcad_app = None
        self.worksheet = None
        self.is_connected = False
        self.mathcad_py = None

    def connect(self, visible: bool = False) -> bool:
        try:
            self.mathcad_app = win32com.client.Dispatch("MathcadPrime.Application")
            self.mathcad_app.Visible = visible
            self.is_connected = True
            return True
        except Exception as e:
            logger.error(f"Mathcad connection error: {e}")
            return False

    def open_worksheet(self, file_path: str) -> bool:
        if not self.is_connected:
            return False
        try:
            # 尝试使用 MathcadPy
            try:
                self.mathcad_py = MathcadPy.Mathcad()
                self.worksheet = self.mathcad_py.open(Path(file_path).as_posix())
                return True
            except Exception as e:
                logger.error(f"MathcadPy error: {e}")
                # 回退到 win32com
                self.worksheet = self.mathcad_app.Open(Path(file_path).as_posix())
                return True
        except Exception as e:
            logger.error(f"Error opening worksheet: {e}")
            return False

    def get_inputs(self) -> List[str]:
        if not self.worksheet:
            return []
        try:
            if self.mathcad_py:
                inputs = self.worksheet.inputs()
                return list(inputs) if inputs else []
            else:
                inputs = self.worksheet.Inputs
                return [inp.Alias for inp in inputs]
        except Exception as e:
            logger.error(f"Error getting inputs: {e}")
            return []

    def get_outputs(self) -> List[str]:
        if not self.worksheet:
            return []
        try:
            if self.mathcad_py:
                outputs = self.worksheet.outputs()
                return list(outputs) if outputs else []
            else:
                outputs = self.worksheet.Outputs
                return [out.Alias for out in outputs]
        except Exception as e:
            logger.error(f"Error getting outputs: {e}")
            return []

    def set_real_input(self, alias: str, value: float, units: str = "", preserve_worksheet_units: bool = False) -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                self.worksheet.set_real_input(alias, value, units, preserve_worksheet_units)
            else:
                self.worksheet.SetRealInput(alias, value, units)
            return True
        except Exception as e:
            logger.error(f"Error setting input {alias}: {e}")
            return False

    def set_string_input(self, alias: str, value: str) -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                self.worksheet.set_string_input(alias, value)
            else:
                self.worksheet.SetStringInput(alias, value)
            return True
        except Exception as e:
            logger.error(f"Error setting string input {alias}: {e}")
            return False

    def set_matrix_input(self, alias: str, values: List[List[float]], units: str = "") -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                self.worksheet.set_matrix_input(alias, values, units)
            else:
                self.worksheet.SetMatrixInput(alias, values, units)
            return True
        except Exception as e:
            logger.error(f"Error setting matrix input {alias}: {e}")
            return False

    def get_real_output(self, alias: str) -> Optional[float]:
        if not self.worksheet:
            return None
        try:
            if self.mathcad_py:
                value, units, error = self.worksheet.get_real_output(alias)
                return value if error == 0 else None
            else:
                value, units, error = self.worksheet.GetRealOutput(alias)
                return value if error == 0 else None
        except Exception as e:
            logger.error(f"Error getting output {alias}: {e}")
            return None

    def get_matrix_output(self, alias: str) -> Optional[List[List[float]]]:
        if not self.worksheet:
            return None
        try:
            if self.mathcad_py:
                value, units, error = self.worksheet.get_matrix_output(alias)
                return value if error == 0 else None
            else:
                value, units, error = self.worksheet.GetMatrixOutput(alias)
                return value if error == 0 else None
        except Exception as e:
            logger.error(f"Error getting matrix output {alias}: {e}")
            return None

    def get_string_output(self, alias: str) -> Optional[str]:
        if not self.worksheet:
            return None
        try:
            if self.mathcad_py:
                value, error = self.worksheet.get_string_output(alias)
                return value if error == 0 else None
            else:
                value, error = self.worksheet.GetStringOutput(alias)
                return value if error == 0 else None
        except Exception as e:
            logger.error(f"Error getting string output {alias}: {e}")
            return None

    def get_all_regions(self) -> List[Dict]:
        if not self.worksheet:
            return []
        try:
            regions = []
            if self.mathcad_py:
                # MathcadPy 可能不支持此方法
                pass
            else:
                count = self.worksheet.RegionCount
                for i in range(count):
                    region = self.worksheet.GetRegion(i)
                    region_info = {}
                    region_info['index'] = i
                    region_info['type'] = getattr(region, 'Type', 'Unknown')
                    region_info['top'] = getattr(region, 'Top', 0)
                    region_info['left'] = getattr(region, 'Left', 0)
                    region_info['bottom'] = getattr(region, 'Bottom', 0)
                    region_info['right'] = getattr(region, 'Right', 0)
                    regions.append(region_info)
            return regions
        except Exception as e:
            logger.error(f"Error getting regions: {e}")
            return []

    def get_text_region(self, index: int) -> Optional[str]:
        if not self.worksheet:
            return None
        try:
            if self.mathcad_py:
                # MathcadPy 可能不支持此方法
                return None
            else:
                text = self.worksheet.GetTextRegion(index)
                return text
        except Exception as e:
            logger.error(f"Error getting text region {index}: {e}")
            return None

    def set_text_region(self, index: int, text: str) -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                # MathcadPy 可能不支持此方法
                return False
            else:
                self.worksheet.SetTextRegion(index, text)
                return True
        except Exception as e:
            logger.error(f"Error setting text region {index}: {e}")
            return False

    def find_text_region_by_content(self, search_text: str) -> Optional[int]:
        regions = self.get_all_regions()
        for region in regions:
            if region['type'] == 'Text':
                content = self.get_text_region(region['index'])
                if content and search_text in content:
                    return region['index']
        return None

    def replace_text_in_region(self, index: int, old_text: str, new_text: str) -> bool:
        if not self.worksheet:
            return False
        try:
            content = self.get_text_region(index)
            if content:
                new_content = content.replace(old_text, new_text)
                return self.set_text_region(index, new_content)
            return False
        except Exception as e:
            logger.error(f"Error replacing text in region {index}: {e}")
            return False

    def calculate(self) -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                # MathcadPy 没有 sync_worksheet 方法，直接调用 calculate
                self.worksheet.calculate()
            else:
                self.worksheet.Calculate()
            return True
        except Exception as e:
            logger.error(f"Error calculating worksheet: {e}")
            return False

    def save(self) -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                # MathcadPy 没有 sync_worksheet 方法，直接调用 save
                self.worksheet.save()
            else:
                self.worksheet.Save()
            return True
        except Exception as e:
            logger.error(f"Error saving worksheet: {e}")
            return False

    def save_as(self, file_path: str, format_type: str = "mcdx") -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                # MathcadPy 可能不支持 save_as
                self.worksheet.save()
            else:
                self.worksheet.SaveAs(Path(file_path).as_posix(), format_type)
            return True
        except Exception as e:
            logger.error(f"Error saving worksheet as: {e}")
            return False

    def save_as_pdf(self, file_path: str) -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                # MathcadPy 的 save_as 支持 PDF 导出
                self.worksheet.save_as(Path(file_path).as_posix())
            else:
                self.worksheet.SaveAs(Path(file_path).as_posix(), "PDF")
            return True
        except Exception as e:
            logger.error(f"Error saving as PDF: {e}")
            return False

    def close(self) -> bool:
        if not self.worksheet:
            return False
        try:
            if self.mathcad_py:
                # MathcadPy 没有 close 方法，直接关闭 worksheet
                pass
            else:
                self.worksheet.Close()
            self.worksheet = None
            return True
        except Exception as e:
            logger.error(f"Error closing worksheet: {e}")
            return False

    def quit(self):
        if self.mathcad_app:
            try:
                self.mathcad_app.Quit()
            except Exception as e:
                logger.error(f"Error quitting Mathcad: {e}")
        self.is_connected = False
