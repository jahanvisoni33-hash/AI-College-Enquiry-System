(() => {
  const stops = [
    { id: 'exterior', type: '01 · CAMPUS GROUNDS', title: 'ACNJ University', text: 'A first look at a fictional university inspired by Oxford’s historic academic architecture.', button: 'Enter the welcome hall', room: 'OXFORD UNIVERSITY · QUEEN ELIZABETH HOUSE', photo: 'https://www.qeh.ox.ac.uk/sites/default/files/styles/mobile_large_banner/public/2023-07/About_banner.jpg.webp?itok=SOAdBz8I', alt: 'University of Oxford Queen Elizabeth House exterior', href: 'https://www.qeh.ox.ac.uk/about-us' },
    { id: 'lobby', type: '02 · MAIN BUILDING', title: 'Welcome lobby', text: 'A calm reception with a clear arrival point and warm university interiors.', button: 'Visit a classroom', room: 'OXFORD UNIVERSITY · PLANT SCIENCES RECEPTION', photo: 'https://www.accessguide.ox.ac.uk/sites/default/files/accessguide/images/media/plant_sciences_-_reception_-_1_of_2_.jpg', alt: 'Plant Sciences reception at the University of Oxford', href: 'https://www.accessguide.ox.ac.uk/biology-south-parks-road' },
    { id: 'classroom', type: '03 · LEARNING WING', title: 'Lecture theatre', text: 'Tiered seating and lecture desks show one of the places where Oxford students gather to learn.', button: 'Explore the library', room: 'OXFORD UNIVERSITY · DYSON PERRINS LECTURE THEATRE', photo: 'https://www.accessguide.ox.ac.uk/sites/default/files/accessguide/images/media/dyson_perrins_-_lecture_theatres_-_2_of_2_.jpg', alt: 'Lecture theatre in Oxford’s Dyson Perrins Building', href: 'https://www.accessguide.ox.ac.uk/dyson-perrins-building' },
    { id: 'library', type: '04 · LEARNING COMMONS', title: 'Radcliffe Science Library', text: 'A real Oxford reading room with study desks, bookshelves, and a quiet place to focus.', button: 'Visit the science lab', room: 'BODLEIAN LIBRARIES · RADCLIFFE SCIENCE LIBRARY', photo: 'https://www.bodleian.ox.ac.uk/sites/default/files/bodreader/images/media/rsl-opening-hours.jpg', alt: 'Reading room of the Radcliffe Science Library, Oxford', href: 'https://www.bodleian.ox.ac.uk/libraries/rsl?a=63526' },
    { id: 'lab', type: '05 · DISCOVERY WING', title: 'Chemistry teaching lab', text: 'A modern practical laboratory with purpose-built benches and equipment for hands-on study.', button: 'See the auditorium', room: 'OXFORD UNIVERSITY · CHEMISTRY TEACHING LABORATORY', photo: 'https://www.accessguide.ox.ac.uk/sites/default/files/accessguide/gallery/chemistry_teaching_lab_teaching_labs_4of11.jpg', alt: 'Teaching laboratory at Oxford’s Chemistry Department', href: 'https://www.accessguide.ox.ac.uk/chemistry-teaching-laboratory' },
    { id: 'auditorium', type: '06 · ARTS CENTER', title: 'University lecture hall', text: 'A spacious lecture theatre with tiered seats and warm timber details.', button: 'Return to the entrance', room: 'OXFORD UNIVERSITY MUSEUM OF NATURAL HISTORY · LECTURE THEATRE', photo: 'https://oumnh.ox.ac.uk/sites/default/files/oumnh/images/media/lecture_theatre2.jpg', alt: 'Lecture theatre at the Oxford University Museum of Natural History', href: 'https://oumnh.ox.ac.uk/lecture-theatre' }
  ];
  const scene = document.getElementById('scene');
  const photo = document.getElementById('scenePhoto');
  const type = document.getElementById('sceneType');
  const title = document.getElementById('sceneName');
  const text = document.getElementById('sceneText');
  const counter = document.getElementById('sceneCounter');
  const credit = document.getElementById('photoCredit');
  const next = document.getElementById('nextStop');
  const changePhoto = (index) => {
    const stop = stops[(index + stops.length) % stops.length];
    scene.classList.add('is-changing');
    window.setTimeout(() => {
      scene.dataset.place = stop.id;
      photo.src = stop.photo;
      photo.alt = stop.alt;
      type.textContent = stop.type;
      title.textContent = stop.title;
      text.textContent = stop.text;
      counter.textContent = `${String(stops.indexOf(stop) + 1).padStart(2, '0')} / ${String(stops.length).padStart(2, '0')}`;
      credit.textContent = `${stop.room} · Photo ↗`;
      credit.href = stop.href;
      next.innerHTML = `${stop.button} <span>→</span>`;
      document.querySelectorAll('.stop').forEach(button => button.classList.toggle('active', button.dataset.stop === stop.id));
      scene.classList.remove('is-changing');
    }, 260);
  };
  document.querySelectorAll('.stop').forEach(button => button.addEventListener('click', () => changePhoto(stops.findIndex(stop => stop.id === button.dataset.stop))));
  next.addEventListener('click', () => changePhoto((stops.findIndex(stop => stop.id === scene.dataset.place) + 1) % stops.length));
  document.getElementById('previousStop').addEventListener('click', () => changePhoto((stops.findIndex(stop => stop.id === scene.dataset.place) + stops.length - 1) % stops.length));
  document.getElementById('resetTour').addEventListener('click', () => changePhoto(0));
  photo.addEventListener('error', () => scene.classList.add('photo-unavailable'));
  photo.addEventListener('load', () => scene.classList.remove('photo-unavailable'));
  window.addEventListener('keydown', event => {
    if (event.key === 'ArrowRight' || event.key === 'ArrowDown') changePhoto((stops.findIndex(stop => stop.id === scene.dataset.place) + 1) % stops.length);
    else if (event.key === 'ArrowLeft' || event.key === 'ArrowUp') changePhoto((stops.findIndex(stop => stop.id === scene.dataset.place) + stops.length - 1) % stops.length);
    else if (event.key === 'Escape') location.href = 'index.html';
  });
  changePhoto(0);
})();
