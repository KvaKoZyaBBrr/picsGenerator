from PIL import Image
import json
import qrcode
from pathlib import Path

def CreateWall(width:int, heigh:int, color:str):
    return Image.new(mode="RGB",size=(width,heigh), color=color)

def CreateCode(fill_color:str, back_color:str, word:str, box_size:int, border:int):
    qr = qrcode.QRCode(
        version=1,
        error_correction=qrcode.constants.ERROR_CORRECT_L,
        box_size=box_size,
        border=border,
    )
    qr.add_data(word)
    qr.make(fit=True)

    return qr.make_image(fill_color=fill_color, back_color=back_color)
#.\_venv\Scripts\python.exe .\test.py
configFile = open('config.json')
config = json.load(configFile)
for i in range(0, len(config["words"])):
    wall = CreateWall(config["width"],config["heigh"], config["wallColor"])
    codeSize = config["width"]/800*config["percent"]
    code = CreateCode(config["codeColor"], config["wallColor"], config["words"][i], codeSize, config["codeBorder"])
    wall.paste(code, (config["codePosition_x"], config["codePosition_y"]))
    Path("./pics").mkdir(parents=True, exist_ok=True)
    wall.save(f"./pics/{config["name"]}_{str(i)}.jpg")