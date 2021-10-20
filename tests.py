import prototype
import sys
import cv2 as cv
import numpy as np


if len(sys.argv) > 2:
    img = cv.imread("ftest" + sys.argv[2] + ".png")

    if sys.argv[1].startswith("fobjs_"):
        if sys.argv[1].endswith("sam"):
            ans = prototype.find_objs(img, prototype.Samurai)
        elif sys.argv[1].endswith("gb"):
            ans = prototype.find_objs(img, prototype.GoldBag)
        else:
            ans = prototype.find_objs(img, prototype.Bird)
            ans += prototype.find_objs(img, prototype.Burger)

        print("'find_objs' returned ->",["x: {0}, y: {1}".format(
                an.x, an.y) for an in ans],
               "\n tuple was of length:", len(ans))

    elif sys.argv[1].startswith("fetch_"):
        if sys.argv[1].endswith("sm"):
            ans = prototype.fetch_sm(img, prototype.GS1)
        elif sys.argv[1].endswith("gb"):
            ans = prototype.fetch_gb(img, prototype.GS1)
        elif sys.argv[1].endswith("enms"):
            imga = cv.imread("test" + sys.argv[2] + ".png")
            imgb = cv.imread("test" + str(int(sys.argv[2])+1) + ".png")
            ans = prototype.fetch_enms((imga, imgb), prototype.GS1)
           

        
        if not (type(ans) is tuple):
            anss = (ans,)
        else:
            anss = ans

        for ans in anss:
            print("'fetch' returned ->",
            "x: {0}, y: {1}".format(ans.position.x, 
                                    ans.position.y),
            "count: {0}".format(ans.count)
            if type(ans) is prototype.GoldBag
            else "direction: {0}, state: {1}, speed: {2}"
            .format(ans.direction, ans.state, ans.speed
                if not (type(ans) is prototype.Samurai) else
                ans.SPEED))

elif len(sys.argv) > 1: 
    if sys.argv[1] == "actions":
        gs = prototype.GameState(prototype.MAP_1)
        gs.gb.position = prototype.Point(500, 370)
        gs.samurai.position = prototype.Point(670, 100)
        res = prototype.intervene(gs)
        img = next(prototype.frame_gen("demo.avi"))
        print(res)

        def unpack(tpl):
            old_pnt = None
            for pnt in tpl:
                if not (old_pnt is None):
                    prototype.cv.line(img, (old_pnt.x, old_pnt.y), (pnt.x, pnt.y), (0, 255, 0), 3)
                gs.enemies += (prototype.Burger(None, None, 0, (pnt.x, pnt.y)),)
                old_pnt = pnt
                

        unpack(res)
        prototype.draw(img, gs, None)
        prototype.cv.waitKey(0)

else:
    try:
        f_gen = prototype.frame_gen("demo.avi")
        bgr_img = next(f_gen)
        print("frame_gen - test 1 ->", len(bgr_img.shape) == 3)
    except e:
        print(e)
