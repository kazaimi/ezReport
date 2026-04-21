"""
Mathcad 变量映射管理器

用于管理软件内部变量与 Mathcad 模板变量之间的映射关系。
"""

from typing import Dict, List, Optional
from ezReport.models.mathcad_variables import (
    TemplateVariable,
    VariableType,
    MATHCAD_TEMPLATE_VARIABLES,
    INTERNAL_VARIABLE_MAPPING,
    get_variable_by_alias,
    get_input_variables,
    get_output_variables,
    get_input_alias_list,
    get_output_alias_list,
    map_internal_to_mathcad,
    map_mathcad_to_internal
)


class MathcadVariableManager:
    """Mathcad 变量管理器"""
    
    def __init__(self):
        self._variables = MATHCAD_TEMPLATE_VARIABLES
        self._internal_mapping = INTERNAL_VARIABLE_MAPPING
    
    def get_all_variables(self) -> List[TemplateVariable]:
        """获取所有变量"""
        return self._variables
    
    def get_input_variables(self) -> List[TemplateVariable]:
        """获取所有输入变量"""
        return [var for var in self._variables if var.var_type == VariableType.INPUT]
    
    def get_output_variables(self) -> List[TemplateVariable]:
        """获取所有输出变量"""
        return [var for var in self._variables if var.var_type == VariableType.OUTPUT]
    
    def get_variable_by_alias(self, alias: str) -> Optional[TemplateVariable]:
        """根据别名获取变量"""
        return get_variable_by_alias(alias)
    
    def get_variable_by_internal_name(self, internal_name: str) -> Optional[TemplateVariable]:
        """根据内部名称获取变量"""
        mathcad_alias = self.map_internal_to_mathcad(internal_name)
        if mathcad_alias:
            return get_variable_by_alias(mathcad_alias)
        return None
    
    def map_internal_to_mathcad(self, internal_name: str) -> Optional[str]:
        """将内部变量名称映射到 Mathcad 模板变量别名"""
        return map_internal_to_mathcad(internal_name)
    
    def map_mathcad_to_internal(self, mathcad_alias: str) -> Optional[str]:
        """将 Mathcad 模板变量别名映射到内部变量名称"""
        return map_mathcad_to_internal(mathcad_alias)
    
    def get_input_alias_list(self) -> List[str]:
        """获取所有输入变量别名列表"""
        return get_input_alias_list()
    
    def get_output_alias_list(self) -> List[str]:
        """获取所有输出变量别名列表"""
        return get_output_alias_list()
    
    def get_all_aliases(self) -> List[str]:
        """获取所有变量别名列表"""
        return [var.mathcad_alias for var in self._variables]
    
    def get_variables_by_type(self, var_type: VariableType) -> List[TemplateVariable]:
        """根据类型获取变量"""
        return [var for var in self._variables if var.var_type == var_type]
    
    def get_variables_by_chinese_name(self, chinese_name: str) -> List[TemplateVariable]:
        """根据中文名称搜索变量"""
        return [var for var in self._variables if chinese_name in var.chinese_name]
    
    def get_variables_by_english_name(self, english_name: str) -> List[TemplateVariable]:
        """根据英文名称搜索变量"""
        return [var for var in self._variables if english_name in var.english_name]


# 全局实例
variable_manager = MathcadVariableManager()
