This is a code repository of my final engineering project targeted at improving the naviagtion experience of visually imapired individuals within a selected region of the Obafemi Awolowo Univerisity Landscape.
The project is tri-functional. But it is divided into two key sections of performance: the detection system and the navigation system.
The detection system is made up of an obstacle detection subsystem, and an object(image) detection system built using a pre-trained YOLOv8n architecture, and ultrasonic technology
The YOLOv8 model was finetuned with a 3456 image dataset with 10 classes with a 6 hours optimised training time on google colab with best model mAP achieving  70%
The navigation system was made up of a JSON map that was developed solely for the purpose of this project. The mapping was done using Google Earth, best path was achieved using a mapping algorithm.
Co-ordinate extraction was not optimum but sufficed for the purpose of the research.
The real-time user's location was achieved using a GPS module which matches the current location using the Haversine formula
I hope it helps in your project.
