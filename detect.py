from matplotlib import pyplot as plt
import cv2 as cv
import numpy as np
import pyautogui as pag
import math
from pynput.keyboard import Controller
from time import sleep
import sys
from os.path import isfile

kbd = Controller()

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

	return boxes

def draw_attack(direct, img):
	cv.putText(img, "Attack " + direct, (500, 500), cv.FONT_HERSHEY_SIMPLEX,
						0.5, (0, 255, 0), 2)
	
def detect(img):
	def attack(samu, enemy):
		attack_dist = 120
		samu = [samu[1], samu[0]]
		enemy = [enemy[1], enemy[0]]

		def direction_nattack():
			x_diff = samu[0] - enemy[0]
			y_diff = samu[1] - enemy[1]

			if abs(x_diff) >= abs(y_diff):
				if x_diff < 0:
					draw_attack("Right", img)
				else:
					draw_attack("Left", img)
			else:
				if y_diff < 0:
					draw_attack("Bottom", img)
		
		if math.dist(samu, enemy) <= attack_dist:
			direction_nattack()
		

		
	hsv = cv.cvtColor(img, cv.COLOR_BGR2HSV)

	gold_lower = np.array([20, 125, 255])
	gold_upper = np.array([128, 218, 255])
	gold_bag = cv.inRange(hsv, gold_lower, gold_upper)	
	draw_bounding_box(gold_bag, img, "Gold Bag")
	
	samurai_lower = np.array([75, 130, 170])
	samurai_upper = np.array([120, 200, 255])
	samurai = cv.inRange(hsv, samurai_lower, samurai_upper)
	sam = draw_bounding_box(samurai, img, "Samurai")

	bird_lower = np.array([80, 115, 140])
	bird_upper = np.array([255, 120, 255])
	bird = cv.inRange(hsv, bird_lower, bird_upper)
	bds = draw_bounding_box(bird, img, "Enemy Bird")

	burger_lower = np.array([15, 120, 164])
	burger_upper = np.array([20, 140, 240])
	burger = cv.inRange(hsv, burger_lower, burger_upper)
	brgs = draw_bounding_box(burger, img, "Enemy Burger")

	blades_lower = np.array([97, 107, 92])
	blades_upper = np.array([97, 108, 135])
	blades = cv.inRange(hsv, blades_lower, blades_upper)
	blds = draw_bounding_box(blades, img, "Blade")

	if sam:
		if brgs:
			for brg in brgs:
				attack(sam[0], brg)
			for brd in bds:
				attack(sam[0], brd)

	return img


if __name__ == "__main__":
	paused = False
	if sys.argv[1] == "0":
		PRED = "record/ss"
		SUFF = ".png"
		i = 0
		while isfile(PRED + str(i) + SUFF):
			img = cv.imread(PRED + str(i) + SUFF)
			anotated = detect(img)
			resized = cv.resize(img, (750, 500))
			
			cv.imshow("live", resized)
			
			i += 1
			
			if cv.waitKey(1) == ord("q"):
				break
	else:
		stream = cv.VideoCapture("demo.avi")
		write = False	
		i = 0
		while stream.isOpened():
			if not paused:
				ret, frame = stream.read()
			
				if ret:
					frame = frame[200:800, 400:1500, ::]
					if write: 
						cv.imwrite("test" + str(i) + ".png", frame)
						i += 1
					anotated = detect(frame)
		
					resized = cv.resize(anotated, (750, 500))
		
			cv.imshow("live", resized)

			key = cv.waitKey(1)

			if key == ord("q"):
				break
			elif key == ord("p"):
				write = True
				#paused = not paused
			
		stream.release()
		
	cv.destroyAllWindows()

