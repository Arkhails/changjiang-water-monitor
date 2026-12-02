# -*- coding: utf-8 -*-
import tkinter as tk
from tkinter import ttk, messagebox
import os
import ee
import requests

ee.Initialize(project="ee-st0rm")

yangtze_estuary = ee.Geometry.Rectangle([121.6, 31.2, 122.2, 31.6])


class NDWISystem:
    def __init__(self, root):
        self.root = root
        self.root.title("长江入海口 NDWI 批量下载系统")
        self.root.geometry("360x350")

        self.save_path = r"D:\Yangze_Data"
        if not os.path.exists(self.save_path):
            os.makedirs(self.save_path)

        main_frame = tk.Frame(root)
        main_frame.pack(pady=25, padx=25)

        ttk.Label(main_frame, text="起始年份：").grid(row=0, column=0, pady=5, sticky="w")
        self.start_year = tk.StringVar(value="2013")
        start_combo = ttk.Combobox(main_frame, textvariable=self.start_year, width=10)
        start_combo['values'] = [str(y) for y in range(2013, 2024)]
        start_combo.grid(row=0, column=1, padx=10, pady=5)

        ttk.Label(main_frame, text="终止年份：").grid(row=1, column=0, pady=5, sticky="w")
        self.end_year = tk.StringVar(value="2023")
        end_combo = ttk.Combobox(main_frame, textvariable=self.end_year, width=10)
        end_combo['values'] = [str(y) for y in range(2013, 2024)]
        end_combo.grid(row=1, column=1, padx=10, pady=5)

        ttk.Button(main_frame, text="批量下载 NDWI", command=self.batch_ndwi).grid(row=2, column=0, columnspan=2,
                                                                                   pady=8, sticky="ew")
        ttk.Button(main_frame, text="批量提取水体", command=self.batch_water).grid(row=3, column=0, columnspan=2,
                                                                                   pady=8, sticky="ew")
        ttk.Button(main_frame, text="打开文件目录", command=self.open_folder).grid(row=4, column=0, columnspan=2,
                                                                                   pady=8, sticky="ew")

        self.status_label = ttk.Label(main_frame, text="状态：系统已就绪")
        self.status_label.grid(row=5, column=0, columnspan=2, pady=15)

    def check_years(self):
        try:
            s = int(self.start_year.get())
            e = int(self.end_year.get())
        except:
            messagebox.showerror("错误", "请选择有效年份")
            return None

        if e < s:
            messagebox.showerror("错误", "终止年份必须大于等于起始年份")
            return None

        return s, e

    def mask_clouds(self, image):
        qa = image.select('QA_PIXEL')
        mask = qa.bitwiseAnd(1 << 3).eq(0) \
            .And(qa.bitwiseAnd(1 << 4).eq(0)) \
            .And(qa.bitwiseAnd(1 << 5).eq(0))
        return image.updateMask(mask)

    def batch_ndwi(self):
        years = self.check_years()
        if not years:
            return

        s, e = years

        for year in range(s, e + 1):
            self.status_label.config(text=f"正在处理：{year}年 NDWI")
            self.root.update()

            start = f"{year}-06-01"
            end = f"{year}-09-30"

            img_col = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
                .filterBounds(yangtze_estuary) \
                .filterDate(start, end) \
                .map(self.mask_clouds)

            img = img_col.median()
            img = img.updateMask(img.select('SR_B3').gt(0))

            ndwi = img.normalizedDifference(['SR_B3', 'SR_B5']).rename('NDWI')

            path = os.path.join(self.save_path, f"NDWI_{year}.tif")
            url = ndwi.getDownloadURL({
                'region': yangtze_estuary,
                'scale': 100,
                'crs': 'EPSG:4326',
                'format': 'GeoTIFF'
            })

            r = requests.get(url, stream=True)
            with open(path, 'wb') as f:
                f.write(r.content)

        self.status_label.config(text="全部年份 NDWI 下载完成")
        messagebox.showinfo("完成", f"已下载 {s} 至 {e} 年 NDWI 数据")

    def batch_water(self):
        years = self.check_years()
        if not years:
            return

        s, e = years

        for year in range(s, e + 1):
            self.status_label.config(text=f"正在处理：{year}年 水体提取")
            self.root.update()

            start = f"{year}-06-01"
            end = f"{year}-09-30"

            img_col = ee.ImageCollection('LANDSAT/LC08/C02/T1_L2') \
                .filterBounds(yangtze_estuary) \
                .filterDate(start, end) \
                .map(self.mask_clouds)

            img = img_col.median()
            img = img.updateMask(img.select('SR_B3').gt(0))

            ndwi = img.normalizedDifference(['SR_B3', 'SR_B5'])
            water = ndwi.gt(0)

            path = os.path.join(self.save_path, f"Water_{year}.tif")
            url = water.getDownloadURL({
                'region': yangtze_estuary,
                'scale': 100,
                'crs': 'EPSG:4326',
                'format': 'GeoTIFF'
            })

            r = requests.get(url, stream=True)
            with open(path, 'wb') as f:
                f.write(r.content)

        self.status_label.config(text="全部年份 水体提取完成")
        messagebox.showinfo("完成", f"已提取 {s} 至 {e} 年水体数据")

    def open_folder(self):
        os.startfile(self.save_path)


if __name__ == "__main__":
    root = tk.Tk()
    app = NDWISystem(root)
    root.mainloop()