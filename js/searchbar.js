document.getElementById('searchbar').addEventListener('keyup', function() {
  let input = this.value.toLowerCase();
  let divs = document.getElementsByClassName('resource');
  let noResult = document.getElementById('no-result');
  let hasMatch = false;
  
  for (let i = 0; i < divs.length; i++) {
    let content = divs[i].textContent || divs[i].innerText;
    if (content.toLowerCase().includes(input)) {
      divs[i].style.display = ''; // show
      noResult.style.display = 'none';
      hasMatch = true;
    } else {
      divs[i].style.display = 'none'; // hide
    }
  }

  if (hasMatch === false) {
        noResult.style.display = 'block';
    }
});