from taskutil import BiliBiliInteractionClient
from getBV import BiliBiliFavListFetcher
import time


## 将需要点赞投稿的视频 保存到收藏夹内  默认一个收藏夹支持40个视频
# 填写收藏夹ID  可以在网页上打开收藏夹，查看URL中的media_id参数值 即为收藏夹ID
#media_ids = [
#"media_id", 
#"media_id"]  # 替换为你的收藏夹ID列表


#使用网页获取的cookie  只需要  SESSDATA 和 bili_jct 两个值即可   格式如下：
#cookie = "SESSDATA=xxx; bili_jct=xxx"



client = BiliBiliInteractionClient(cookie)
getBV = BiliBiliFavListFetcher(cookie)


for media_id in media_ids:
    bvlist = getBV.fetch_bvlist(media_id)
    #print(f"media_id={media_id} bvlist={bvlist}")
    for item in bvlist:
        aid = item["aid"]
        bvid = item["bvid"]
        #print(f"处理视频: aid={aid}, bvid={bvid}")
        try:
            client.process_video(aid=aid, bvid=bvid)
            time.sleep(1)  # 等待1秒，避免请求过快
        except Exception as e:
            print(f"处理视频失败: aid={aid}, bvid={bvid}, 错误: {e}")
            break

