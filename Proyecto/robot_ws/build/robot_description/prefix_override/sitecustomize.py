import sys
if sys.prefix == '/home/josu/Dev/Python/EntornoROS':
    sys.real_prefix = sys.prefix
    sys.prefix = sys.exec_prefix = '/home/josu/Dev/Semestre-2027-1/Python/robot_ws/install/robot_description'
