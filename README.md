# 长江入海口长时序水体遥感自动化监测系统
毕业设计｜GEE + ArcGIS + Python2.7 + Tkinter

## 简介
针对长江入海口复杂河口环境，搭建一套自动化NDWI水体监测系统。串联GEE云端遥感计算与ArcGIS本地空间分析，实现2013–2023年Landsat影像自动去云、NDWI水体提取、批量GIS预处理、面积时序统计、变化检测制图，Tkinter图形界面一键运行，减少人工操作带来的误差。

## 技术组成
GEE、Landsat 8、NDWI、ArcPy、Python2.7、Tkinter
- ndwi_system.py：主界面、流程调度、GEE交互
- arcgis_tool_py27.py：ArcGIS批量空间处理工具

## 输出成果
逐年水体面积统计表、NDWI差值图、水体增减变化分布图。目视解译验证总体精度≥90%。

## 备注
影像不入库，程序自动从GEE下载至本地D:\Yangze_Data。

## 运行说明
1. 环境：Python2.7，安装依赖
```bash
pip install -r requirements.txt
2. 提前配置 Google Earth Engine 账号授权
3. 运行主程序：python src/ndwi_system.py
4. 打开 Tkinter 图形界面，设置研究区、时间范围，执行水体提取与时序分析
5. arcgis_tool_py27.py 在 ArcGIS 环境中调用，完成后处理、面积统计
