/* ============================================================
   Build section — one chapter per part
   ------------------------------------------------------------
   The stage is a single pinned frame. Chapters scroll over it
   and the photograph changes with the chapter you are on, so
   the change happens inside the image, not only in the text.

   To swap a photograph: replace photos/step-01.jpg ... step-08.jpg
   at 1600x1200 (4:3) or larger. Nothing else has to change.
   Credits for the photographs are in CREDITS.md.
   ============================================================ */

window.BUILD = {
  steps: [
    {
      file: 'photos/step-01.jpg',
      alt: 'An ESP32-WROOM-32 development board on a dark surface.',
      title: 'The board',
      line: 'Everything else on the car is wired to this, so it comes out of the box first.',
      list: [
        'ESP32-WROOM-32 module, two rows of pins',
        'Micro-USB at the end for flashing and serial',
        'BOOT and EN buttons on the board itself',
        'The 2.4 GHz radio is the sensor the whole project runs on'
      ]
    },
    {
      file: 'photos/step-02.jpg',
      alt: 'A two-wheel-drive robot chassis with gear motors and yellow wheels.',
      title: 'The chassis',
      line: 'Two gear motors, two wheels, one plate: the whole footprint of the car.',
      list: [
        '2WD plate with the motors clamped underneath',
        'Both shafts pointing out the same side',
        'Wheels press straight onto the shafts',
        'Caster on the tail so it can turn in place'
      ]
    },
    {
      file: 'photos/step-03.jpg',
      alt: 'Two 18650 lithium cells sitting in yellow holders.',
      title: 'Power',
      line: 'Two cells in a holder, and the board runs off them for the length of a survey.',
      list: [
        '2 x 18650 lithium cells',
        'Holder screws down to the top plate',
        'Cells come out for charging, so the holder stays wired',
        'Weight sits low and between the wheels'
      ]
    },
    {
      file: 'photos/step-04.jpg',
      alt: 'A panel-mount slide switch with three solder legs.',
      title: 'The switch',
      line: 'One switch between the cells and everything else, where a finger can reach it.',
      list: [
        'Slide switch, three legs: common, on, off',
        'In line with the positive lead from the cells',
        'Has to carry the motors, not just the board',
        'Mounted at the edge, not under a wheel'
      ]
    },
    {
      file: 'photos/step-05.jpg',
      alt: 'An L298N dual H-bridge motor driver board.',
      title: 'The driver',
      line: 'The board cannot push a motor on its own, so the L298N sits between them.',
      list: [
        'Dual H-bridge: two motors, forwards and back',
        'OUT1 to OUT4 land the two motors, one side each',
        'IN1 to IN4 take the logic from the ESP32',
        'Same command to both sides drives the car straight'
      ]
    },
    {
      file: 'photos/step-06.jpg',
      alt: 'A bundle of coloured jumper wires with female ends.',
      title: 'Wiring',
      line: 'Every connection is a jumper, so the car can be taken apart and put right.',
      list: [
        'Four jumpers from the ESP32 to IN1-IN4',
        'Two for the IMU on the I2C bus',
        'Two for the sonar: trigger and echo',
        'One colour per job, so the next photo still makes sense'
      ]
    },
    {
      file: 'photos/step-07.jpg',
      alt: 'A GY-521 MPU-6050 gyroscope and accelerometer module.',
      title: 'The IMU',
      line: 'It knows how far the car has turned, so a route does not drift after a corner.',
      list: [
        'GY-521 board with the MPU-6050 on it',
        'Four wires: power, ground, SDA, SCL',
        'Mounted flat, because it measures the car, not the deck',
        'Feeds the heading the survey log is written against'
      ]
    },
    {
      file: 'photos/step-08.jpg',
      alt: 'An HC-SR04 ultrasonic distance sensor.',
      title: 'The sonar',
      line: 'The last part on, and the one that keeps the car out of walls.',
      list: [
        'HC-SR04: two transducers, one sends, one listens',
        'Trigger and echo on two pins',
        'Facing forward, clear of the wheels',
        'Reads the gap ahead before each step of the route'
      ]
    }
  ]
};
