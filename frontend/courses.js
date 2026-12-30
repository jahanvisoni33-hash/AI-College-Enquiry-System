(() => {
  const filters = [...document.querySelectorAll('.filter')];
  const grid = document.getElementById('courseGrid');
  const search = document.getElementById('courseSearch');
  const status = document.querySelector('.course-note');
  let activeFilter = 'all';
  let cards = [];

  const setStatus = (message) => { if (status) status.textContent = message; };
  const filterCourses = () => {
    const query = (search?.value || '').trim().toLowerCase();
    cards.forEach((card) => {
      const matchesGroup = activeFilter === 'all' || card.dataset.category === activeFilter;
      const matchesText = !query || card.textContent.toLowerCase().includes(query);
      card.hidden = !(matchesGroup && matchesText);
    });
  };
  const categoryFor = (department = '') => {
    const value = department.toLowerCase();
    if (value.includes('arts') || value.includes('humanities')) return 'arts';
    if (value.includes('management') || value.includes('commerce')) return 'business';
    return 'science';
  };
  const textElement = (tag, className, text) => {
    const element = document.createElement(tag);
    if (className) element.className = className;
    element.textContent = text || '';
    return element;
  };
  const makeCard = (course, index) => {
    const category = categoryFor(course.department_name);
    const card = document.createElement('article');
    card.className = 'course-card';
    card.dataset.category = category;
    const top = document.createElement('div');
    top.className = 'course-card-top';
    top.append(textElement('span', '', course.course_level || 'COURSE'));
    top.append(textElement('span', '', String(index + 1).padStart(2, '0')));
    card.append(top, textElement('h3', '', course.course_name));
    card.append(textElement('p', '', course.description || course.eligibility || 'Details are not listed in the database.'));
    const bottom = document.createElement('div');
    bottom.className = 'course-card-bottom';
    bottom.append(textElement('span', '', course.department_name || 'Department not listed'));
    bottom.append(textElement('b', '', '↗'));
    card.append(bottom);
    return card;
  };

  const loadCourses = async () => {
    if (!grid) return;
    setStatus('Loading courses from the ACNJ database…');
    try {
      const response = await fetch('/api/courses');
      const result = await response.json();
      if (!response.ok || !result.ok) throw new Error(result.error || 'Courses could not be loaded.');
      if (!Array.isArray(result.data) || result.data.length === 0) throw new Error('No course records are available in the database.');
      grid.replaceChildren(...result.data.map(makeCard));
      cards = [...grid.querySelectorAll('.course-card')];
      setStatus('Courses and descriptions are loaded from the ACNJ database.');
      filterCourses();
    } catch (error) {
      grid.replaceChildren();
      cards = [];
      setStatus(error instanceof TypeError
        ? 'Could not reach the ACNJ server. Start Flask and refresh this page.'
        : (error.message || 'Courses could not be loaded.'));
    }
  };

  filters.forEach((button) => button.addEventListener('click', () => {
    activeFilter = button.dataset.filter;
    filters.forEach((item) => item.classList.toggle('active', item === button));
    filterCourses();
  }));
  search?.addEventListener('input', filterCourses);

  const menuButton = document.querySelector('.menu-toggle');
  const nav = document.querySelector('.nav-wrap nav');
  if (menuButton && nav) {
    menuButton.addEventListener('click', () => nav.classList.toggle('open'));
    nav.querySelectorAll('a').forEach((link) => link.addEventListener('click', () => nav.classList.remove('open')));
  }
  loadCourses();
})();
