// Work in progress for auto logout if token expires


// if (!localStorage.getItem('authToken')){
//     window.location.href = 'login.html';
// }

// function getAuthHeaders() {
//   const token = localStorage.getItem("authToken");

//   return {
//     "Content-Type": "application/json",
//     ...(token ? { Authorization: `Bearer ${token}` } : {}),
//   };
// }

// async function authFetch(url, options = {}) {
//     const token = localStorage.getItem("authToken");

//     const headers = {
//         "Content-Type": "application/json",
//         ...(token ? { Authorization: `Bearer ${token}` } : {}),
//         ...options.headers,
//     };

//     const response = await fetch(url, {...options, headers});

//     if (response.status === 401) {
//         localStorage.removeItem("authToken");
//         window.location.href = '/login.html';
//         return Promise.reject("Session expired");
//     }

//     return response;
// }