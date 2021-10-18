from matplotlib import pyplot as plt
import cv2 as cv
import numpy as np
import sys


def draw_bounding_box(mask, img, title="None"):
	res = np.where(mask == 255)
	yes = res[0]
	xes = res[1]
	boxes = []
	thresh = 40
	for iy, ix in zip(yes, xes):
		close = False
		if boxes:
			for box in boxes:
				if (abs(box[0] - iy) > thresh) or (abs(box[1] - ix) > thresh):
					continue
				else:
					close = True
					break
			if close: continue 

		boxes.append((iy, ix))
		cv.putText(img, title, (ix - 25 - 15, iy - 25 - 15), cv.FONT_HERSHEY_SIMPLEX,
					0.5, (0, 0, 255), 2)
		cv.rectangle(img, (ix - 25, iy - 25), (ix + 35, iy + 35), (0, 0, 255), 3)





if __name__ == "__main__":
	img = cv.imread("ftest" + sys.argv[1] +  ".png")
	gray = cv.imread("ftest" + sys.argv[1] +  ".png", 0) 
#	n = 150
#	test = cv.Canny(gray, n, n + 100)
#	lines = cv.HoughLinesP(test, 1, np.pi / 180, 100, minLineLength=75, maxLineGap=30)
#	for line in lines: 
#		x1, y1, x2, y2 = line[0]
#		if abs(y2 - y1) > 5 or y1 < 120: continue 
#		cv.line(img,(x1,y1),(x2,y2),(0, 0, 255), 5)	

	hsv = cv.cvtColor(img, cv.COLOR_BGR2HSV)

	# Use BGR instead of RGB
	#lower_green = np.array([50, 150, 50])
	#upper_green = np.array([200, 255, 200])
	#platform = cv.inRange(hsv, lower_green, upper_green)

	#gold_lower = np.array([20, 125, 255])
	#gold_upper = np.array([128, 218, 255])
	#gold_bag = cv.inRange(hsv, gold_lower, gold_upper)	
	#draw_bounding_box(gold_bag, img, "Gold Bag")
	
	#samurai_lower = np.array([75, 130, 170])
	#samurai_upper = np.array([120, 200, 255])
	#samurai = cv.inRange(hsv, samurai_lower, samurai_upper)
	#draw_bounding_box(samurai, img, "Samurai")

	#bird_lower = np.array([80, 115, 140])
	#bird_upper = np.array([255, 120, 255])
	#bird = cv.inRange(hsv, bird_lower, bird_upper)
	#draw_bounding_box(bird, img, "Enemy Bird")

	#burger_lower = np.array([15, 120, 164])
	#burger_upper = np.array([20, 140, 240])
	#burger = cv.inRange(hsv, burger_lower, burger_upper)
	#draw_bounding_box(burger, img, "Enemy Burger")

	blades_lower = np.array([97, 107, 92])
	blades_upper = np.array([97, 108, 135])
	blades = cv.inRange(hsv, blades_lower, blades_upper)
	draw_bounding_box(blades, img, "Blades")

	plt.subplot(111)
	plt.imshow(cv.cvtColor(img, cv.COLOR_BGR2RGB))
	plt.title("Original")
	plt.xticks([])
	plt.yticks([])
	

	plt.show()
