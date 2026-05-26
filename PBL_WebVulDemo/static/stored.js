const urlParams = new URLSearchParams(window.location.search);
const name = urlParams.get('name');

if (name) {
    localStorage.setItem('userName', name);
}

const storedName = localStorage.getItem('userName');
if (storedName) {
    const greeting = document.getElementById('greeting');
    greeting.innerHTML = `Xin chào, ${storedName}`;
}
