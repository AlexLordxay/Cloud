# Обкладинка «Небо новорічної ночі»: село, ялинка й Сіріус (кадр 0, більший Сіріус) -> videos/newyear2027_cover.jpg   (з videos/tools)
import sys, numpy as np; sys.path.insert(0, 'scenes/newyear2027'); sys.path.insert(0, '.')
import render as R, compose as C, eng as E, nycam as N, nycomp as NC
from PIL import Image
img, s = R.night(R.cam(N.pitch(16.5, 62, N.cam_vil(0)[0])), N.hor2eq()); c = R.cam(N.pitch(16.5, 62, N.cam_vil(0)[0])); x, y, z = R.at(s, *R.SIR); NC.star(img, x, y, 3.6, (.62, .84, 1.12)); img = R.under(img, R.pano('panoB', 'panoB', c)); img = R.smokes(img, c, 22); R.frost(img, 22); a = R.post(img, 22)
im = Image.fromarray(E.to_u8(a)).convert('RGBA'); C.draw_logo(im, 72, 215, 1, 0)
C.draw_block(im, 'НЕБО\nНОВОРІЧНОЇ\nНОЧІ', C.font('Unbounded.ttf', 104, 700), 480, 1); C.draw_block(im, 'гляньте у вікно опівночі', C.font('Unbounded.ttf', 48, 600), 1085, 1, fill=(255, 214, 130)) if 0 else C.draw_block(im, 'куди дивитися опівночі', C.font('Unbounded.ttf', 50, 600), 700, 1, fill=(255, 214, 130))
im.convert('RGB').save('../newyear2027_cover.jpg', quality=92)
