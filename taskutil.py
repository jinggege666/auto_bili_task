import requests
import json
import logging
from typing import Optional, Dict, Tuple
from dataclasses import dataclass

# 配置日志
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

@dataclass
class VideoStatus:
    """视频互动状态"""
    favorite: bool
    like: bool
    coin: int

class BiliBiliInteractionClient:
    """B站视频互动自动化客户端"""
    
    # API 端点 (GET 接口)
    USER_INFO_URL = "https://api.bilibili.com/x/web-interface/nav"  # GET
    VIDEO_STATUS_URL = "https://api.bilibili.com/x/web-interface/archive/relation"  # GET
    FAV_FOLDERS_URL = "https://api.bilibili.com/x/v3/fav/folder/created/list-all"  # GET
    
    # API 端点 (POST 接口)
    LIKE_URL = "https://api.bilibili.com/x/web-interface/archive/like"  # POST
    COIN_URL = "https://api.bilibili.com/x/web-interface/coin/add"  # POST
    FAV_RESOURCE_URL = "https://api.bilibili.com/x/v3/fav/resource/deal"  # POST
    
    DEFAULT_HEADERS = {
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/76.0.3809.132 Safari/537.36',
    }
    
    def __init__(self, cookie: str, csrf: Optional[str] = None):
        """
        初始化客户端
        
        Args:
            cookie: Bilibili 会话 Cookie 字符串
            csrf: CSRF token (可选，如不提供则从cookie中自动提取bili_jct)
        """
        self.cookie = cookie
        self.csrf = csrf or self._extract_csrf_from_cookie(cookie)
        self.headers = self.DEFAULT_HEADERS.copy()
        self.headers['Cookie'] = cookie
        self.session = requests.Session()
        self.session.headers.update(self.headers)

        # 在初始化时立即获取用户信息和默认收藏夹（mid, uname, default_folder_id）
        self.mid: Optional[int] = None
        self.uname: Optional[str] = None
        self.default_folder_id: Optional[int] = None
        try:
            self.mid, self.uname = self.get_user_info()
        except Exception as e:
            logger.error(f"初始化时获取用户信息失败: {e}")
            self.mid, self.uname = None, None

        if self.mid is not None:
            try:
                self.default_folder_id = self.get_default_folder_id(self.mid)
            except Exception as e:
                logger.error(f"初始化时获取默认收藏夹失败: {e}")
                self.default_folder_id = None

        logger.info(f"初始化完成 - mid: {self.mid}, uname: {self.uname}, default_folder_id: {self.default_folder_id}")
    
    def _extract_csrf_from_cookie(self, cookie: str) -> str:
        """
        从cookie字符串中提取bili_jct (csrf token)
        
        Args:
            cookie: Cookie字符串
            
        Returns:
            csrf token值
        """
        import re
        match = re.search(r'bili_jct=([^;]+)', cookie)
        if match:
            csrf_token = match.group(1)
            logger.info(f"✓ 从cookie中提取csrf token: {csrf_token}")
            return csrf_token
        logger.warning("⚠ 无法从cookie中提取bili_jct，请手动提供csrf参数")
        return ''
        
    def _make_request(self, method: str, url: str, **kwargs) -> Dict:
        """
        发送HTTP请求，统一处理错误
        
        Args:
            method: HTTP方法 (GET/POST)
            url: 请求URL
            **kwargs: 其他参数
            
        Returns:
            响应JSON数据
            
        Raises:
            Exception: 请求失败时抛出
        """
        try:
            if method.upper() == 'GET':
                response = self.session.get(url, **kwargs)
            else:
                response = self.session.post(url, **kwargs)
            
            response.raise_for_status()
            data = response.json()
            
            # 检查API返回的code
            if data.get('code') != 0:
                raise Exception(f"API返回错误: {data.get('message', '未知错误')}")
            
            return data.get('data', {})
        except requests.RequestException as e:
            logger.error(f"请求失败: {e}")
            raise

    
    def get_user_info(self) -> Tuple[int, str]:
        """
        获取当前用户的mid和用户名
        
        Returns:
            (mid, 用户名)
        """
        logger.info("正在获取用户信息...")
        data = self._make_request('GET', self.USER_INFO_URL)
        mid = data.get('mid')
        uname = data.get('uname')
        logger.info(f"✓ 获取用户信息成功 - mid: {mid}, 用户名: {uname}")
        return mid, uname
    
    def get_default_folder_id(self, mid: int) -> Optional[int]:
        """
        获取默认收藏夹ID
        
        Args:
            mid: 用户mid
            
        Returns:
            默认收藏夹ID，如果不存在返回None
        """
        logger.info(f"正在获取用户 {mid} 的默认收藏夹...")
        params = {'up_mid': mid}
        data = self._make_request('GET', self.FAV_FOLDERS_URL, params=params)
        
        fav_list = data.get('list', [])
        for folder in fav_list:
            if folder.get('title') == '默认收藏夹':
                folder_id = folder.get('id')
                logger.info(f"✓ 默认收藏夹ID: {folder_id}")
                return folder_id
        
        logger.warning("未找到默认收藏夹")
        return None
    
    def check_video_status(self, aid: int, bvid: str) -> VideoStatus:
        """
        检查视频的互动状态 (点赞、投币、收藏等)
        
        Args:
            aid: 视频aid
            bvid: 视频bvid
            
        Returns:
            VideoStatus 对象
        """
        logger.info(f"正在检查视频状态 - aid: {aid}, bvid: {bvid}")
        params = {'aid': aid, 'bvid': bvid}
        data = self._make_request('GET', self.VIDEO_STATUS_URL, params=params)
        
        status = VideoStatus(
            favorite=data.get('favorite', False),
            like=data.get('like', False),
            coin=data.get('coin', 0)
        )
        
        logger.info(f"✓ 视频状态 - 点赞: {status.like}, 投币: {status.coin}, 收藏: {status.favorite}")
        return status
    
    def process_video(self, aid: int, bvid: str) -> Dict:
        """
        仅检查单个视频的互动状态
        Args:
            aid: 视频aid
            bvid: 视频bvid
        Returns:
            执行结果字典
        """
        logger.info(f"\n{'='*50}")
        logger.info(f"开始处理视频: {bvid}")
        logger.info(f"{'='*50}")
        status = self.check_video_status(aid, bvid)
        if status.like:
            logger.info("视频已点赞，无需操作")
        else:
            logger.info("视频未点赞，执行点赞操作")
            response = requests.post(self.LIKE_URL, headers=self.headers, data={
                'aid': aid,
                'like': 1,
                'from_spmid': '',
                "spmid": "333.788.0.0",
                "statistics": '{"appId":100,"platform":5}',
                "eab_x": "2",
                "ramval": "5",
                "source": "web_normal",
                "ga": "1",
                'csrf': self.csrf
            })
            if response.status_code == 200 and response.json().get('code') == 0:   
                logger.info("✓ 点赞成功")
                
        if status.coin == 0:  
            logger.info("视频未投币，执行投币操作")
            newheaders = self.headers.copy()
            newheaders['Referer'] = f"https://www.bilibili.com/video/{bvid}"
            response = requests.post(self.COIN_URL, headers=newheaders, data={
                'aid': aid,
                'multiply': 1,
                'select_like': 0,
                "cross_domain": "true",
                'from_spmid': '',
                "spmid": "333.788.0.0",
                "statistics": '{"appId":100,"platform":5}',
                "eab_x": "2",
                "ramval": "5",
                "source": "web_normal",
                "ga": "1",
                'csrf': self.csrf
            })
            if response.status_code == 200 and response.json().get('code') == 0:
                logger.info("✓ 投币成功")
        else:
            logger.info("视频已投币，无需操作")
        
        if status.favorite:
            logger.info("视频已收藏，无需操作")
        else:
            logger.info("视频未收藏，执行收藏操作")
            if self.default_folder_id is not None:
                response = requests.post(self.FAV_RESOURCE_URL, headers=self.headers, data={
                    'rid': aid,
                    'type': 2,
                    'add_media_ids': self.default_folder_id,
                    'del_media_ids': '',
                    'platform': 'web',
                    'from_spmid': '',
                    "spmid": "333.788.0.0",
                    "statistics": '{"appId":100,"platform":5}',
                    'csrf': self.csrf
                })
                if response.status_code == 200 and response.json().get('code') == 0:
                    logger.info("✓ 收藏成功")
                else:
                    logger.error("✗ 收藏失败")
            else:
                logger.error("无法执行收藏操作，因为没有默认收藏夹ID")
        return True

def main():
    """主函数 - 使用示例"""
    # 从环境或配置文件读取cookie
    cookie = ""
    # 初始化客户端（csrf会自动从cookie中提取）
    client = BiliBiliInteractionClient(cookie)
    
    # 处理视频列表
    videos = [
        {'aid': "", 'bvid': ""},
        # 可以添加更多视频
    ]
    
    for video in videos:
        try:
            result = client.process_video(
                aid=video['aid'],
                bvid=video['bvid']
            )
            if result:
                logger.info(f"✓ 视频 {video['bvid']} 处理完成")
             
        except Exception as e:
            logger.error(f"处理视频 {video['bvid']} 失败: {e}")
    
    # 输出摘要


if __name__ == '__main__':
    main()


