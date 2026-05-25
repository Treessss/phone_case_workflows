#target photoshop

// 获取传递的参数
var psdFilePath = arguments[0];  // PSD 文件路径
var imageFilePath = arguments[1];  // 图像文件路径
var outputFolderPath = arguments[2];  // 输出文件夹路径
var psdName = arguments[3];  // PSD 文件名

// 输出传递的参数，帮助调试
$.writeln("PSD 文件路径: " + psdFilePath);
$.writeln("图像文件路径: " + imageFilePath);
$.writeln("输出文件夹路径: " + outputFolderPath);
$.writeln("PSD 文件名: " + psdName);

// 获取图像的文件名（不包括扩展名）
var imageFileName = new File(imageFilePath).name.split('.')[0];
$.writeln("原图像名称: " + imageFileName);

// 打开 PSD 文件
var psdDoc = app.open(new File(psdFilePath));
$.writeln("成功打开 PSD 文件: " + psdFilePath);

// 获取所有智能对象图层
var layers = psdDoc.artLayers;
$.writeln("图层数量: " + layers.length);

var foundSmartObject = false;

// 遍历所有图层，寻找名称为“插画#”的智能对象
for (var i = 0; i < layers.length; i++) {
    var layer = layers[i];
    $.writeln("检查图层 " + i + ": " + layer.name + ", 类型: " + layer.kind);

    if (layer.kind == LayerKind.SMARTOBJECT && layer.name.indexOf("插画#") !== -1) {
        $.writeln("找到目标智能对象层: " + layer.name);

        var file = new File(imageFilePath);
        if (!file.exists) {
            $.writeln("错误: 替换文件不存在 -> " + imageFilePath);
            continue;
        }

        try {
            app.activeDocument.activeLayer = layer;  // 选中当前智能对象层
            var idplacedLayerReplaceContents = stringIDToTypeID("placedLayerReplaceContents");
            var desc = new ActionDescriptor();
            desc.putPath(charIDToTypeID("null"), file);
            desc.putBoolean(charIDToTypeID("ASts"), true);
            executeAction(idplacedLayerReplaceContents, desc, DialogModes.NO);

            $.writeln("成功替换智能对象内容: " + layer.name);
        } catch (e) {
            $.writeln("替换智能对象失败: " + e);
        }

        foundSmartObject = true;
        break;
    }
}


if (foundSmartObject) {
    try {
        // 确保目标文件夹存在
        var outputFolder = new Folder(outputFolderPath);
        if (!outputFolder.exists) {
            outputFolder.create();
        }

        // 确保文档是 RGB 颜色模式，否则转换
        if (psdDoc.mode !== DocumentMode.RGB) {
            psdDoc.changeMode(ChangeMode.RGB);
            $.writeln("已转换文档至 RGB 模式");
        }

        // 确保文档为 8 位/通道
        if (psdDoc.bitsPerChannel !== BitsPerChannelType.EIGHT) {
            psdDoc.bitsPerChannel = BitsPerChannelType.EIGHT;
            $.writeln("已将文档转换为 8 位/通道");
        }

        // 生成输出路径
        var outputFileName = imageFileName + "_" + psdName.split('.')[0] + ".jpg";
        var outputFilePath = new File(outputFolder.fsName + "/" + outputFileName);

        // 创建 JPEG 选项
        var jpegOptions = new JPEGSaveOptions();
        jpegOptions.quality = 12; // 最高质量

        // 确保 Photoshop 当前激活此文档
        app.activeDocument = psdDoc;

        // 保存为 JPEG
        $.writeln("正在保存为 JPEG 格式...");
        psdDoc.saveAs(outputFilePath, jpegOptions, true);
        $.writeln("图片已成功保存到：" + outputFilePath.fsName);

    } catch (e) {
        $.writeln("错误：无法保存 JPEG，错误详情：" + e);
        alert("保存 JPEG 失败：" + e);
    }
} else {
    $.writeln("没有找到名称为“插画#”的智能对象层！");
    alert("没有找到名称为“插画#”的智能对象层！");
}


// 关闭 PSD 文件
psdDoc.close(SaveOptions.DONOTSAVECHANGES);
$.writeln("PSD 文件已关闭。");
