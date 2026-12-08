/* ============================================================
   Build section — photo slots
   ------------------------------------------------------------
   Swap path for real photos:
   1. Drop your photo in build/photos/ with the same filename
      (step-01.jpg ... step-08.jpg). Landscape, 4:3, 1600x1200
      or bigger. Nothing else has to change.
   2. If your shot is framed differently, set `focal` for that
      step: "50% 50%" is centre, "60% 40%" moves the crop right
      and up. It only changes what part of the photo is visible
      when the frame crops it.
   3. Hotspot dots are per step, in percentages of the photo:
      x:0 is the left edge, y:0 the top. Re-pick them in a
      browser by opening index.html?calibrate=1 and clicking
      the photo — it prints the numbers to copy back here.
   ============================================================ */

window.BUILD = {
  placeholder: true,   // set to false once every photo is a real one — hides the badge and the file line
  aspect: '4 / 3',
  steps: [
    {
      id: '01',
      file: 'photos/step-01.jpg',
      title: 'Kit check',
      body: 'Every part on the table before anything gets screwed down. Two gear motors, the chassis plates, wheels and caster, the driver board, the ESP32, the IMU, the sonar, cells and holder.',
      look: 'Nothing missing, nothing cracked, the ESP32 pins straight.',
      focal: '50% 50%',
      spots: [
        { x: 26, y: 42, label: 'chassis plates' },
        { x: 62, y: 55, label: 'motors + wheels' },
        { x: 40, y: 72, label: 'electronics' }
      ]
    },
    {
      id: '02',
      file: 'photos/step-02.jpg',
      title: 'Motors and wheels',
      body: 'Both gear motors clip into the chassis with the shafts pointing out the same side, then the wheels press onto the shafts and the caster goes on the tail.',
      look: 'Both motors sit level and the wheels turn without rubbing the plate.',
      focal: '50% 55%',
      spots: [
        { x: 33, y: 58, label: 'gear motor' },
        { x: 71, y: 62, label: 'wheel' },
        { x: 50, y: 82, label: 'caster' }
      ]
    },
    {
      id: '03',
      file: 'photos/step-03.jpg',
      title: 'Battery and switch',
      body: 'The two-cell holder screws to the top plate and the switch goes in the gap beside it. Leads are cut to length here, not left coiled.',
      look: 'The holder sits flat and the switch clicks cleanly.',
      focal: '50% 50%',
      spots: [
        { x: 42, y: 46, label: '18650 holder' },
        { x: 70, y: 38, label: 'switch' }
      ]
    },
    {
      id: '04',
      file: 'photos/step-04.jpg',
      title: 'Motor driver',
      body: 'The L298N mounts on the deck and the two motors land on OUT1-OUT4. Motor A on one side, motor B on the other, so a straight command drives the car straight.',
      look: 'Four motor wires, none crossed, and the terminal screws tight.',
      focal: '50% 50%',
      spots: [
        { x: 50, y: 44, label: 'L298N' },
        { x: 30, y: 62, label: 'OUT1 / OUT2' },
        { x: 70, y: 62, label: 'OUT3 / OUT4' }
      ]
    },
    {
      id: '05',
      file: 'photos/step-05.jpg',
      title: 'ESP32 mounted',
      body: 'The board goes above the driver on standoffs, USB port facing an edge you can reach with a cable once the car is assembled.',
      look: 'The USB end is reachable and no header pin is shorting on the deck.',
      focal: '50% 45%',
      spots: [
        { x: 46, y: 40, label: 'ESP32' },
        { x: 74, y: 52, label: 'USB end' }
      ]
    },
    {
      id: '06',
      file: 'photos/step-06.jpg',
      title: 'Logic wiring',
      body: 'Four jumpers from the ESP32 to IN1-IN4, two for the IMU on I2C, two for the sonar. Colour per function so the next photo still makes sense.',
      look: 'Every jumper seated, no wire crossing a wheel or the caster.',
      focal: '50% 45%',
      spots: [
        { x: 38, y: 38, label: 'IN1-IN4' },
        { x: 62, y: 34, label: 'I2C to IMU' },
        { x: 62, y: 66, label: 'sonar trigger/echo' }
      ]
    },
    {
      id: '07',
      file: 'photos/step-07.jpg',
      title: 'First power-up',
      body: 'Switch on with the car on blocks, serial monitor open. The first sketch spins each motor forward, then back, so you can see a reversed pair before it drives.',
      look: 'Both wheels spin the same way on the same command.',
      focal: '50% 50%',
      spots: [
        { x: 30, y: 60, label: 'wheel direction' },
        { x: 66, y: 36, label: 'serial monitor' }
      ]
    },
    {
      id: '08',
      file: 'photos/step-08.jpg',
      title: 'On the floor',
      body: 'Cables tied down, car on the floor, first survey run. This is the shot that goes at the top of the page.',
      look: 'It drives a straight line and turns without dragging a wire.',
      focal: '50% 58%',
      spots: [
        { x: 50, y: 60, label: 'the car, finished' }
      ]
    }
  ]
};
