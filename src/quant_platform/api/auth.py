"""
身份与权限占位
后续可接 OAuth2/OpenID Connect、JWT、角色（管理员/研究员/只读）。
"""
from typing import Optional

# 占位：从请求中解析用户与角色
def get_user_and_role(token: Optional[str] = None) -> tuple[Optional[str], Optional[str]]:
    return None, None
