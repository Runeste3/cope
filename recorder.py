from mss import mss
import numpy as np
import cv2 as cv


FILE = "record/"



if __name__ == "__main__":
	with mss() as sct:
		i = 0
		monitor = {"top": 100, "left": 400, "width": 1280, "height": 720}
		while True:
			img = sct.grab(monitor)
			img = np.array(img)
			#cv.imshow("test", img)
			cv.imwrite(FILE + "ss" + str(i) + ".png", img)
			i += 1
			
			#if cv.waitKey(25) & 0xFF == ord("q"):
			#	cv.destroyAllWindows()
			#	break