# -*- coding: utf-8 -*-
# Python 2.7 + ArcGIS 10.8 专用
import Tkinter as tk
import ttk
import tkMessageBox
import tkFileDialog
import os
import arcpy
from arcpy.sa import *
import xlwt
import sys
reload(sys)
sys.setdefaultencoding('utf8')

arcpy.CheckOutExtension("Spatial")
arcpy.env.overwriteOutput = True
arcpy.env.cellSize = 30

class ArcGISWaterTool:
    def __init__(self, root):
        self.root = root
        self.root.title("ArcGIS水体分析工具")
        self.root.geometry("460x720")

        self.path = r"D:\Yangze_Data"
        if not os.path.exists(self.path):
            os.makedirs(self.path)

        frame = tk.Frame(root)
        frame.pack(pady=20, padx=20)

        # 年份选择
        tk.Label(frame, text="起始年份：").grid(row=0, column=0, pady=4, sticky="w")
        self.start_year = tk.StringVar(value="2013")
        start_combo = ttk.Combobox(frame, textvariable=self.start_year, width=10)
        start_combo['values'] = [str(y) for y in range(2013, 2024)]
        start_combo.grid(row=0, column=1, padx=10, pady=4)

        tk.Label(frame, text="终止年份：").grid(row=1, column=0, pady=4, sticky="w")
        self.end_year = tk.StringVar(value="2023")
        end_combo = ttk.Combobox(frame, textvariable=self.end_year, width=10)
        end_combo['values'] = [str(y) for y in range(2013, 2024)]
        end_combo.grid(row=1, column=1, padx=10, pady=4)

        # 批量处理按钮
        ttk.Button(frame, text="统一坐标系 WGS84 UTM51N", command=self.batch_project).grid(row=2, column=0, columnspan=2, pady=5, sticky="ew")
        ttk.Button(frame, text="批量裁剪（NDWI+Water）", command=self.batch_clip).grid(row=3, column=0, columnspan=2, pady=5, sticky="ew")
        ttk.Button(frame, text="批量水体去噪", command=self.batch_smooth).grid(row=4, column=0, columnspan=2, pady=5, sticky="ew")
        ttk.Button(frame, text="批量栅格转面", command=self.batch_raster_to_polygon).grid(row=5, column=0, columnspan=2, pady=5, sticky="ew")
        ttk.Button(frame, text="批量统计面积（矢量）", command=self.batch_calculate_area_from_shp).grid(row=6, column=0, columnspan=2, pady=5, sticky="ew")

        # 对比年份
        tk.Label(frame, text="对比图年份1：").grid(row=7, column=0, pady=4, sticky="w")
        self.year_a = tk.StringVar(value="2013")
        c1 = ttk.Combobox(frame, textvariable=self.year_a, width=10)
        c1['values'] = [str(y) for y in range(2013, 2024)]
        c1.grid(row=7, column=1, padx=10, pady=4)

        tk.Label(frame, text="对比图年份2：").grid(row=8, column=0, pady=4, sticky="w")
        self.year_b = tk.StringVar(value="2023")
        c2 = ttk.Combobox(frame, textvariable=self.year_b, width=10)
        c2['values'] = [str(y) for y in range(2013, 2024)]
        c2.grid(row=8, column=1, padx=10, pady=4)

        # 对比图
        ttk.Button(frame, text="生成NDWI差值对比图", command=self.create_ndwi_diff).grid(row=9, column=0, columnspan=2, pady=5, sticky="ew")
        ttk.Button(frame, text="生成水体变化对比图", command=self.create_water_change).grid(row=10, column=0, columnspan=2, pady=5, sticky="ew")

        # 查看器（改为直接提示在ArcGIS里设置颜色，避免了所有API错误）
        ttk.Button(frame, text="查看/设置变化图颜色（提示）", command=self.show_color_help).grid(row=11, column=0, columnspan=2, pady=5, sticky="ew")

        ttk.Button(frame, text="打开数据目录", command=self.open_folder).grid(row=12, column=0, columnspan=2, pady=5, sticky="ew")

        self.status = tk.Label(frame, text="状态：就绪", fg="blue")
        self.status.grid(row=13, columnspan=2, pady=10)

    # ===================== 查看器 =====================
    def show_color_help(self):
        tkMessageBox.showinfo("设置颜色说明",
            "请在ArcGIS中设置颜色：\n\n"
            "0 → 背景（设为白色）\n"
            "1 → 消失水体（设为浅蓝色）\n"
            "2 → 新增水体（设为浅红色）\n"
            "3 → 不变水体（设为浅灰色）\n\n"
            "操作步骤：\n"
            "1. 在ArcGIS中加载生成的变化图\n"
            "2. 图层属性 → 符号系统 → 唯一值\n"
            "3. 为0、1、2、3分别设置对应颜色即可")

    def set_status(self, text):
        self.status.config(text="状态：" + text)
        self.root.update()

    def check_years(self):
        try:
            s = int(self.start_year.get())
            e = int(self.end_year.get())
        except:
            tkMessageBox.showerror("错误", "年份无效")
            return None
        if e < s:
            tkMessageBox.showerror("错误", "终止年份≥起始年份")
            return None
        return s, e

    def check_compare_years(self):
        try:
            a = int(self.year_a.get())
            b = int(self.year_b.get())
        except:
            tkMessageBox.showerror("错误", "年份无效")
            return None
        if a == b:
            tkMessageBox.showerror("错误", "年份不能相同")
            return None
        if a >= b:
            tkMessageBox.showerror("错误", "年份1 < 年份2")
            return None
        return (self.year_a.get(), self.year_b.get())

    # ===================== 投影 =====================
    def batch_project(self):
        years = self.check_years()
        if not years: return
        s, e = years
        wgs84_path = os.path.join(self.path, "WGS84")
        if not os.path.exists(wgs84_path): os.makedirs(wgs84_path)
        out_sr = arcpy.SpatialReference(32651)

        for year in range(s, e+1):
            self.set_status("投影：{}年".format(year))
            self.root.update()
            ndwi_in = os.path.join(self.path, "NDWI_{}.tif".format(year))
            water_in = os.path.join(self.path, "Water_{}.tif".format(year))
            ndwi_out = os.path.join(wgs84_path, "NDWI_{}_proj.tif".format(year))
            water_out = os.path.join(wgs84_path, "Water_{}_proj.tif".format(year))
            if os.path.exists(ndwi_in): arcpy.ProjectRaster_management(ndwi_in, ndwi_out, out_sr)
            if os.path.exists(water_in): arcpy.ProjectRaster_management(water_in, water_out, out_sr)
        self.set_status("完成：投影")
        tkMessageBox.showinfo("完成", "坐标投影完成")

    # ===================== 裁剪 =====================
    def batch_clip(self):
        years = self.check_years()
        if not years: return
        s, e = years
        wgs84_path = os.path.join(self.path, "WGS84")
        clip_path = os.path.join(self.path, "Clip")
        if not os.path.exists(clip_path): os.makedirs(clip_path)
        ref = os.path.join(wgs84_path, "NDWI_2013_proj.tif")
        desc = arcpy.Describe(ref)
        extent = "{} {} {} {}".format(desc.extent.XMin, desc.extent.YMin, desc.extent.XMax, desc.extent.YMax)

        for year in range(s, e+1):
            self.set_status("裁剪：{}年".format(year))
            self.root.update()
            ndwi_in = os.path.join(wgs84_path, "NDWI_{}_proj.tif".format(year))
            water_in = os.path.join(wgs84_path, "Water_{}_proj.tif".format(year))
            ndwi_out = os.path.join(clip_path, "NDWI_{}_clip.tif".format(year))
            water_out = os.path.join(clip_path, "Water_{}_clip.tif".format(year))
            if os.path.exists(ndwi_in): arcpy.Clip_management(ndwi_in, extent, ndwi_out)
            if os.path.exists(water_in): arcpy.Clip_management(water_in, extent, water_out)
        self.set_status("完成：裁剪")
        tkMessageBox.showinfo("完成", "批量裁剪完成")

    # ===================== 去噪 =====================
    def batch_smooth(self):
        years = self.check_years()
        if not years: return
        s, e = years
        clip_path = os.path.join(self.path, "Clip")
        filt_path = os.path.join(self.path, "Filtered")
        if not os.path.exists(filt_path): os.makedirs(filt_path)

        for year in range(s, e+1):
            self.set_status("去噪：{}年".format(year))
            self.root.update()
            in_tif = os.path.join(clip_path, "Water_{}_clip.tif".format(year))
            out_tif = os.path.join(filt_path, "Water_{}_filtered.tif".format(year))
            if os.path.exists(in_tif):
                arcpy.gp.MajorityFilter_sa(in_tif, out_tif, "EIGHT", "MAJORITY")
        self.set_status("完成：去噪")
        tkMessageBox.showinfo("完成", "水体去噪完成")

    # ===================== 转面 =====================
    def batch_raster_to_polygon(self):
        years = self.check_years()
        if not years: return
        s, e = years
        filt_path = os.path.join(self.path, "Filtered")
        poly_path = os.path.join(self.path, "Polygon")
        if not os.path.exists(poly_path): os.makedirs(poly_path)

        for year in range(s, e+1):
            self.set_status("转面：{}年".format(year))
            self.root.update()
            in_tif = os.path.join(filt_path, "Water_{}_filtered.tif".format(year))
            out_shp = os.path.join(poly_path, "Water_{}_polygon.shp".format(year))
            if os.path.exists(in_tif):
                arcpy.RasterToPolygon_conversion(in_tif, out_shp, "NO_SIMPLIFY", "VALUE")
        self.set_status("完成：转面")
        tkMessageBox.showinfo("完成", "栅格转面完成")

    # ===================== 面积统计 =====================
    def batch_calculate_area_from_shp(self):
        years = self.check_years()
        if not years: return
        s, e = years
        poly_path = os.path.join(self.path, "Polygon")
        area_path = os.path.join(self.path, "Area")
        if not os.path.exists(area_path): os.makedirs(area_path)
        area_data = []

        for year in range(s, e+1):
            self.set_status("统计面积：{}年".format(year))
            self.root.update()
            shp = os.path.join(poly_path, "Water_{}_polygon.shp".format(year))
            out_shp = os.path.join(area_path, "Water_{}_area.shp".format(year))
            if not os.path.exists(shp): continue
            arcpy.CopyFeatures_management(shp, out_shp)
            if "POLY_AREA" not in [f.name for f in arcpy.ListFields(out_shp)]:
                arcpy.AddField_management(out_shp, "POLY_AREA", "DOUBLE")
            arcpy.CalculateField_management(out_shp, "POLY_AREA", "!shape.area@squaremeters!", "PYTHON")
            total = 0.0
            with arcpy.da.SearchCursor(out_shp, ["POLY_AREA"]) as cursor:
                for r in cursor:
                    if r[0]: total += r[0]
            area_data.append((year, total, total/1000000))

        wb = xlwt.Workbook(encoding='utf8')
        sheet = wb.add_sheet("Area")
        sheet.write(0,0,"YEAR")
        sheet.write(0,1,"AREA_M2")
        sheet.write(0,2,"AREA_KM2")
        for i,(y,m2,km2) in enumerate(area_data,1):
            sheet.write(i,0,y)
            sheet.write(i,1,round(m2,2))
            sheet.write(i,2,round(km2,2))
        xl_path = os.path.join(area_path, "Area.xls")
        wb.save(xl_path)

        self.set_status("完成：面积统计")
        tkMessageBox.showinfo("完成", "面积已保存到 Area.xls")

    # ===================== NDWI差值图 =====================
    def create_ndwi_diff(self):
        y = self.check_compare_years()
        if not y: return
        y1, y2 = y

        self.set_status("生成NDWI差值...")
        self.root.update()

        clip = os.path.join(self.path, "Clip")
        out_dir = os.path.join(self.path, "Photo_NDWI")
        if not os.path.exists(out_dir): os.makedirs(out_dir)

        n1 = os.path.join(clip, "NDWI_{}_clip.tif".format(y1))
        n2 = os.path.join(clip, "NDWI_{}_clip.tif".format(y2))
        out = os.path.join(out_dir, "NDWI对比图_{}_{}.tif".format(y1,y2))

        diff = Raster(n2) - Raster(n1)
        diff.save(out)

        self.set_status("完成：NDWI差值图")
        tkMessageBox.showinfo("成功", "已保存到 Photo_NDWI")

    # ===================== 水体变化图 =====================
    def create_water_change(self):
        y = self.check_compare_years()
        if not y: return
        y1, y2 = y

        self.set_status("生成水体变化图...")
        self.root.update()

        poly = os.path.join(self.path, "Polygon")
        out_dir = os.path.join(self.path, "Photo_Water")
        scratch = arcpy.env.scratchFolder

        shpA = os.path.join(poly, "Water_{}_polygon.shp".format(y1))
        shpB = os.path.join(poly, "Water_{}_polygon.shp".format(y2))
        out = os.path.join(out_dir, "Water变化图_{}_{}.tif".format(y1,y2))

        if not os.path.exists(out_dir):
            os.makedirs(out_dir)

        old = Con(IsNull(Raster(arcpy.FeatureToRaster_conversion(shpA, "Id", scratch + r"\o.tif",30))),0,1)
        new = Con(IsNull(Raster(arcpy.FeatureToRaster_conversion(shpB, "Id", scratch + r"\n.tif",30))),0,1)

        final = Con((old==1)&(new==0),1,
                Con((old==0)&(new==1),2,
                Con((old==1)&(new==1),3,0)))

        final.save(out)

        self.set_status("完成：水体变化图")
        tkMessageBox.showinfo("成功", "0=背景 | 1=消失 | 2=新增 | 3=不变")

    def open_folder(self):
        os.startfile(self.path)

if __name__ == "__main__":
    root = tk.Tk()
    app = ArcGISWaterTool(root)
    root.mainloop()